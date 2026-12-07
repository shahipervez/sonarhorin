"""Where an application goes, so candidates never have to finish on a job board (LinkedIn, NextJobz, Bdjobs…).

For every imported job we look for a route that ends at the EMPLOYER, in this order:
  1. the posting itself says "send your CV to hr@…"            → Apply by email from Sonarhorin (automatic)
  2. the company publishes a recruiting inbox on its own website → Apply by email from Sonarhorin (automatic)
     (hr@ / career@ / jobs@ / recruitment@ … on the company's own domain, found by `fill_company_inboxes`)
  3. the employer's own application page (e.g. LinkedIn's "Apply on company website" link)
                                                               → Sonarhorin prepares CV + cover letter, the
                                                                 candidate submits on the company's page
A job whose only way to apply is a job board's own page ("aggregator-only") is kept in the database but not
listed, unless SHOW_AGGREGATOR_ONLY_JOBS=1. As soon as a route is found it appears on the site automatically.

Himalayas / Jobicy jobs are never re-routed: their API terms say Apply must use their own link.
"""
import logging
import os
import re
import time
import urllib.parse
from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone

from .jobpage import EMAIL_RX, find_apply_email

log = logging.getLogger("sonarhorin.routes")
AGGREGATOR_HOSTS = ("nextjobz.com.bd", "bdjobs.com", "linkedin.com", "himalayas.app", "jobicy.com")
NO_REROUTE_PREFIXES = ("hm:", "jc:")  # board terms: keep their apply link
RECRUIT_LOCAL = re.compile(r"^(?:hr|hrd|hrm|hrbp|hr[._-]\w+|\w+[._-]hr|careers?(?:[._-]\w+)?|jobs?(?:[._-]\w+)?|recruit\w*|talent\w*"
                           r"|hiring|cvs?|resumes?|human[._-]?resources?|join\w*|apply|vacanc\w*|employment|people(?:ops)?)$", re.I)
INBOX_PATHS = ("", "/careers", "/career", "/jobs", "/contact", "/contact-us")


def show_aggregator_only():
    return os.environ.get("SHOW_AGGREGATOR_ONLY_JOBS", "0") == "1"


def is_aggregator(url):
    host = urllib.parse.urlsplit(url or "").netloc.lower().split(":")[0]
    return bool(host) and any(host == h or host.endswith("." + h) for h in AGGREGATOR_HOSTS)


def _url_on_aggregator(field):
    q = Q(pk__in=[])
    for h in AGGREGATOR_HOSTS:
        q |= Q(**{f"{field}__icontains": h})
    return q


def direct_apply_q():
    """Jobs whose application is delivered from Sonarhorin (same rule as Job.effective_channel, in SQL)."""
    inbox = ~Q(apply_email="") | ~Q(company__apply_email="")
    return (Q(apply_channel="partner", company__is_partner=True)
            | (Q(apply_channel="ats", company__ats__in=("greenhouse", "lever")) & ~Q(company__ats_api_key="") & ~Q(external_id=""))
            | (Q(apply_channel__in=("partner", "email")) & inbox))


def aggregator_only_q():
    """Not direct, and the only place to apply is a job board's page."""
    own_careers = ~Q(company__careers_url="") & ~_url_on_aggregator("company__careers_url")
    return ~direct_apply_q() & _url_on_aggregator("apply_url") & ~own_careers


def route(company, text="", employer_url="", fallback_url=""):
    """Job fields for the best route to the employer. `employer_url` = the employer's own apply page if known."""
    email = find_apply_email(text)
    own = employer_url if employer_url and not is_aggregator(employer_url) else ""
    url = (own or fallback_url or "")[:200]
    if email:
        return {"apply_channel": "email", "apply_email": email, "apply_url": url}
    if own:
        return {"apply_channel": "portal", "apply_email": "", "apply_url": url}
    if company is not None and company.apply_email:
        return {"apply_channel": "email", "apply_email": "", "apply_url": url}
    return {"apply_channel": "portal", "apply_email": "", "apply_url": url}


# ------------------------------------------------------------------ recruiting inbox on the company's own site
def _domain(url):
    host = urllib.parse.urlsplit(url or "").netloc.lower().split(":")[0]
    return host[4:] if host.startswith("www.") else host


def recruiting_emails(page_html, domain):
    """Recruiting addresses (hr@, careers@, jobs@…) on the company's own domain, in page order."""
    out = []
    for m in EMAIL_RX.finditer(urllib.parse.unquote(page_html or "")):
        email = m.group(0).rstrip(".").lower()
        local, _, host = email.partition("@")
        if not (host == domain or host.endswith("." + domain)) or not RECRUIT_LOCAL.match(local):
            continue
        if email not in out:
            out.append(email)
    return out


def find_company_inbox(company, fetch=None, sleep=time.sleep):
    """(email, page_url) of a recruiting inbox published on the company's own website, or ('', '')."""
    from . import ats as A
    from .logos import own_site
    fetch = fetch or A.http
    base = own_site(company.website) or own_site(company.careers_url)
    if not base:
        return "", ""
    domain = _domain(base)
    root = "{0.scheme}://{0.netloc}".format(urllib.parse.urlsplit(base))
    pages = []
    if own_site(company.careers_url):
        pages.append(company.careers_url)
    pages += [root + p for p in INBOX_PATHS]
    first = True
    for url in dict.fromkeys(pages):
        try:
            if not A.robots_allows(url):
                continue
            if not first:
                sleep(1.0)
            first = False
            st, body = fetch(url, headers={"Accept": "text/html"})
        except Exception:
            continue
        if st == 200 and isinstance(body, str):
            found = recruiting_emails(body, domain)
            if found:
                return found[0], url
    return "", ""


def upgrade_company_jobs(company):
    """The company now has an inbox: its aggregator-only jobs become 'Apply by email from Sonarhorin'."""
    qs = company.jobs.filter(is_active=True, apply_channel="portal").filter(_url_on_aggregator("apply_url") | Q(apply_url=""))
    for p in NO_REROUTE_PREFIXES:
        qs = qs.exclude(external_id__startswith=p)
    return qs.update(apply_channel="email")


def fill_company_inboxes(limit=30, stale_days=30, fetch=None, sleep=time.sleep):
    """Companies whose open jobs have no direct route: look once a month for a recruiting inbox on their site."""
    from .models import Company, Job
    stats = {"feed": "Company HR inboxes", "created": 0, "updated": 0, "closed": 0, "checked": 0, "found": 0, "jobs_upgraded": 0, "error": ""}
    cutoff = timezone.now() - timedelta(days=stale_days)
    stuck = Job.objects.filter(is_active=True).filter(aggregator_only_q())
    for p in NO_REROUTE_PREFIXES:
        stuck = stuck.exclude(external_id__startswith=p)
    ids = list(stuck.values("company_id").annotate(n=Count("id")).order_by("-n").values_list("company_id", flat=True)[:limit * 4])
    qs = (Company.objects.filter(pk__in=ids, apply_email="").filter(Q(inbox_checked_at__isnull=True) | Q(inbox_checked_at__lt=cutoff))
          .filter(~Q(website="") | ~Q(careers_url="")))
    order = {pk: i for i, pk in enumerate(ids)}
    for c in sorted(qs, key=lambda c: order.get(c.pk, 0))[:limit]:
        stats["checked"] += 1
        try:
            email, src = find_company_inbox(c, fetch=fetch, sleep=sleep)
        except Exception as exc:
            log.info("inbox lookup failed for %s: %s", c, exc)
            email, src = "", ""
        c.inbox_checked_at = timezone.now()
        fields = ["inbox_checked_at"]
        if email:
            c.apply_email, c.apply_email_source = email, src[:500]
            fields += ["apply_email", "apply_email_source"]
            stats["found"] += 1
        c.save(update_fields=fields)
        if email:
            n = upgrade_company_jobs(c)
            stats["jobs_upgraded"] += n
            stats["updated"] += n
    log.info("company inboxes: %s", stats)
    return stats
