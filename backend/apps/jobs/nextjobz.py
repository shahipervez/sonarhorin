"""NextJobz (nextjobz.com.bd) — imported only through what the site itself publishes for crawlers.

* The list of open jobs comes from its public sitemap (sitemap-job-details.xml, listed in its robots.txt).
* robots.txt is checked before every run and its Crawl-delay honoured (at least 1.5 s between requests).
* Only facts are kept: title, employer, location, deadline, experience, skill tags, and the link to the original
  page — no copy of the description text. Every job says "via NextJobz".
* Apply never sends people to NextJobz: the employer's "send your CV to …" address from the posting, else the
  company's own recruiting inbox (apply_routes.py). Jobs with neither aren't listed until one is found.
* Jobs that leave the sitemap are closed. Turn the whole source off with ENABLE_NEXTJOBZ=0.
"""
import html
import json
import logging
import os
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime

from django.utils import timezone
from django.utils.text import slugify

from . import apply_routes as R
from . import ats as A
from .models import Company, Job

log = logging.getLogger(__name__)
SITE = "https://nextjobz.com.bd"
SITEMAP = f"{SITE}/sitemap-job-details.xml"
PREFIX = "nj:"
CODE_RX = re.compile(r"-(IJOB\d+|[A-Z]{2,6}\d{6,})/?$")
TITLE_RX = re.compile(r"^(?P<title>.+?)\s+at\s+(?P<company>.+?)\s+[–—-]\s+(?P<loc>.+?)\s*\|\s*NextJobz\s*$", re.I)
TITLE2_RX = re.compile(r"^(?P<title>.+?)\s+at\s+(?P<company>.+?)\s*\|\s*NextJobz\s*$", re.I)
TAG_RX = {
    "og": re.compile(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', re.I),
    "og2": re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', re.I),
    "title": re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S),
}
MONTHS = "jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec"
DEADLINE_RX = re.compile(rf"deadline\W{{0,20}}(\d{{1,2}})(?:st|nd|rd|th)?\s+({MONTHS})[a-z]*,?\s+(\d{{4}})", re.I)
FRESHER_RX = re.compile(r"\bfreshers?\b|no experience|experience\s*:?\s*(?:not required|n/?a|none)|0\s*(?:years?|yrs?)", re.I)


def enabled():
    return os.environ.get("ENABLE_NEXTJOBZ", "1") != "0"


def sitemap_entries(fetch=A.http):
    """[(url, code, lastmod)] for every job page in the published sitemap."""
    st, body = fetch(SITEMAP, headers={"Accept": "application/xml,text/xml"})
    if st != 200 or not isinstance(body, str):
        raise RuntimeError(f"sitemap answered {st}")
    out = []
    for url in ET.fromstring(body.encode()).iter():
        if not url.tag.endswith("}url") and url.tag != "url":
            continue
        loc = next((c.text for c in url if c.tag.endswith("loc")), "") or ""
        mod = next((c.text for c in url if c.tag.endswith("lastmod")), "") or ""
        if (m := CODE_RX.search(loc.strip())) and loc.startswith(SITE + "/jobs/"):
            out.append((loc.strip(), m.group(1), mod.strip()))
    return out


def _deadline(text, ld):
    if ld.get("validThrough"):
        try:
            return A._date(ld["validThrough"]).date()
        except Exception:
            pass
    if m := DEADLINE_RX.search(text):
        try:
            return datetime.strptime(f"{m.group(1)} {m.group(2)[:3].title()} {m.group(3)}", "%d %b %Y").date()
        except ValueError:
            return None
    return None


def _experience(text, ld):
    """(years, stated). stated=False when the posting doesn't say — the UI then won't claim 'no experience needed'."""
    req = ld.get("experienceRequirements")
    if isinstance(req, dict) and str(req.get("monthsOfExperience", "")).isdigit():
        return int(req["monthsOfExperience"]) // 12, True
    blob = f"{req if isinstance(req, str) else ''} {text}"
    years = None
    for m in A.EXP_RX.finditer(blob):
        win = blob[max(0, m.start() - 80): m.end() + 80].lower()
        if "experience" in win:
            years = int(m.group(1)) if years is None else min(years, int(m.group(1)))
    if years is not None:
        return years, True
    if FRESHER_RX.search(blob):
        return 0, True
    return 0, False


def parse_job_page(page_html):
    """Facts from one NextJobz job page: JSON-LD JobPosting first, then its <title>/og:title. None if unreadable."""
    ld = next(iter(A._ld_postings(page_html)), {}) or {}
    raw_title = ""
    for k in ("og", "og2", "title"):
        if m := TAG_RX[k].search(page_html or ""):
            raw_title = html.unescape(re.sub(r"\s+", " ", m.group(1))).strip()
            break
    title = (ld.get("title") or "").strip()
    org = ld.get("hiringOrganization") or {}
    company = ((org.get("name") if isinstance(org, dict) else str(org or "")) or "").strip()
    loc = A._ld_location(ld) if ld else ""
    if m := (TITLE_RX.match(raw_title) or TITLE2_RX.match(raw_title)):
        title = title or m["title"].strip()
        company = company or m["company"].strip()
        loc = (m.groupdict().get("loc") or "").strip() or loc  # "Gazipur (Tongi)" reads better than "Gazipur, BD"
    if not title or not company:
        return None
    # the job's own text (JSON-LD description) — the full page also holds other jobs in sidebars
    text = A._text(ld["description"]) if ld.get("description") else A._text(page_html)
    years, stated = _experience(text, ld)
    from .scraper import extract_skills, infer_majors
    own_skills = [s.strip() for s in str(ld.get("skills") or "").split(",") if 1 < len(s.strip()) <= 40]
    etype = " ".join(ld["employmentType"]) if isinstance(ld.get("employmentType"), list) else str(ld.get("employmentType") or "")
    etype = etype.lower().replace("_", " ")
    job_type = ("internship" if "intern" in etype else "part_time" if "part" in etype else "full_time" if "full" in etype
                else A._job_type(title, text, etype))
    return {
        "title": html.unescape(title)[:160], "company": html.unescape(company)[:140], "location": (loc or "Bangladesh")[:100],
        "deadline": _deadline(text, ld), "years": years, "stated": stated,
        "posted": A._date(ld["datePosted"]) if ld.get("datePosted") else None,
        "skills": (own_skills or extract_skills(title, text))[:12], "majors": infer_majors(title)[:120],  # title only — descriptions mention unrelated words
        "job_type": job_type, "category_hint": str(ld.get("occupationalCategory") or "")[:80],
        # the employer's own "send your CV to …" address (a fact, not NextJobz's text) → apply from Sonarhorin by email
        "apply_email": __import__("apps.jobs.jobpage", fromlist=["x"]).find_apply_email(text),
    }


def _company(name):
    c = Company.objects.filter(name__iexact=name).first()
    if c:
        return c
    base = slugify(name)[:150] or "company"
    slug, n = base, 2
    while Company.objects.filter(slug=slug).exists():
        slug, n = f"{base}-{n}", n + 1
    return Company.objects.create(name=name, slug=slug, industry="")


def import_nextjobz(max_pages=1500, fetch=A.http, sleep=time.sleep, now=None):
    """One polite pass: read the sitemap, fetch pages we don't have yet (or that changed), close vanished jobs."""
    now = now or timezone.now()
    stats = {"feed": "NextJobz", "created": 0, "updated": 0, "closed": 0, "skipped": 0, "listed": 0, "error": ""}
    if not enabled():
        stats["error"] = "off (ENABLE_NEXTJOBZ=0)"
        return stats
    try:
        import urllib.robotparser
        st, robots = fetch(f"{SITE}/robots.txt", headers={"Accept": "text/plain"})
        rp = urllib.robotparser.RobotFileParser()
        rp.parse((robots if st == 200 and isinstance(robots, str) else "").splitlines())
        agent = A.UA.split("/")[0]
        if st in (401, 403) or not rp.can_fetch(agent, SITEMAP):
            raise RuntimeError("robots.txt does not allow reading the job sitemap")
        delay = max(1.5, float(rp.crawl_delay(agent) or 0))
        entries = sitemap_entries(fetch)
    except Exception as exc:
        stats["error"] = str(exc)[:300]
        log.warning("NextJobz import stopped: %s", exc)
        return stats
    stats["listed"] = len(entries)
    have = dict(Job.objects.filter(external_id__startswith=PREFIX).values_list("external_id", "posted_at"))
    seen = {PREFIX + code for _, code, _ in entries}
    todo = []
    for url, code, mod in entries:
        ext = PREFIX + code
        if ext not in have:
            todo.append((url, ext, mod))
    done = 0
    from . import scheduler
    if todo:
        log.info("NextJobz: %d jobs listed, %d new to read (~%d min)", len(entries), len(todo), len(todo) * (delay + 1) // 60 + 1)
    for url, ext, mod in todo:
        if done >= max_pages:
            break
        if not rp.can_fetch(agent, url):
            stats["skipped"] += 1
            continue
        if done:
            sleep(delay)
        done += 1
        scheduler.PROGRESS.update(source="NextJobz", done=done, total=min(len(todo), max_pages), saved=stats["created"])
        if done % 100 == 0:
            log.info("NextJobz: %d/%d pages read, %d jobs saved", done, min(len(todo), max_pages), stats["created"])
        try:
            st, page = fetch(url, headers={"Accept": "text/html"})
        except Exception:
            stats["skipped"] += 1
            continue
        info = parse_job_page(page) if st == 200 and isinstance(page, str) else None
        if not info or (info["deadline"] and info["deadline"] < timezone.localdate()):
            stats["skipped"] += 1
            continue
        posted = info["posted"] or (A._date(mod) if mod else now)
        existing = Job.objects.filter(external_id=ext).first()
        company = existing.company if existing else _company(info["company"])
        # apply from Sonarhorin, never on NextJobz: the posting's e-mail, else the company's own recruiting inbox
        how = ({"apply_channel": "email", "apply_email": info["apply_email"], "apply_url": url[:200]} if info.get("apply_email")
               else R.route(company, "", "", url))
        fields = {"title": info["title"], "location": info["location"], "remote": bool(re.search(r"remote", info["location"], re.I)),
                  "job_type": info["job_type"], "majors": info["majors"], "experience_max_years": min(info["years"], 30),
                  "experience_stated": info["stated"], "description": "", "requirements": info["skills"], **how, "source": "import", "source_url": url[:200], "posted_at": posted,
                  "deadline": info["deadline"], "is_active": True, "apply_checked_at": now}
        if existing:
            for k, v in fields.items():
                setattr(existing, k, v)
            existing.save()
            stats["updated"] += 1
        else:
            Job.objects.create(company=company, external_id=ext, **fields)
            stats["created"] += 1
    # reopen jobs still listed, close the ones that left the sitemap or passed their deadline
    Job.objects.filter(external_id__in=seen, is_active=False, deadline__gte=timezone.localdate()).update(is_active=True)
    stats["closed"] = (Job.objects.filter(external_id__startswith=PREFIX, is_active=True).exclude(external_id__in=seen).update(is_active=False)
                       + Job.objects.filter(external_id__startswith=PREFIX, is_active=True, deadline__lt=timezone.localdate()).update(is_active=False))
    stats["remaining"] = max(0, len(todo) - done)
    scheduler.PROGRESS.clear()
    log.info("NextJobz: %s", stats)
    return stats


def recheck_apply(max_pages=300, fetch=None, sleep=time.sleep):
    """Jobs imported before e-mail detection existed: read their page once more for a "send your CV to …" address,
    so they get direct apply from Sonarhorin. Robots.txt and the crawl delay are respected; each job is read once."""
    fetch = fetch or A.http
    stats = {"source": "NextJobz apply check", "checked": 0, "email": 0, "created": 0, "updated": 0, "closed": 0, "error": ""}
    import urllib.robotparser
    try:
        st, robots = fetch(f"{SITE}/robots.txt", headers={"Accept": "text/plain"})
    except Exception as exc:
        stats["error"] = str(exc)[:200]
        return stats
    rp = urllib.robotparser.RobotFileParser()
    rp.parse((robots if st == 200 and isinstance(robots, str) else "").splitlines())
    agent = A.UA.split("/")[0]
    delay = max(1.5, float(rp.crawl_delay(agent) or 0))
    qs = Job.objects.filter(external_id__startswith=PREFIX, is_active=True, apply_checked_at__isnull=True).select_related("company").order_by("-posted_at")
    for job in qs[:max_pages]:
        if stats["checked"]:
            sleep(delay)
        stats["checked"] += 1
        email = ""
        if rp.can_fetch(agent, job.source_url):
            try:
                st, page = fetch(job.source_url, headers={"Accept": "text/html"})
                info = parse_job_page(page) if st == 200 and isinstance(page, str) else None
                email = (info or {}).get("apply_email", "")
            except Exception:
                pass
        fields = {"apply_checked_at": timezone.now()}
        if email:
            fields.update(apply_email=email, apply_channel="email")
            stats["email"] += 1
            stats["updated"] += 1
        elif job.company.apply_email:  # the company's own recruiting inbox (apply_routes.fill_company_inboxes)
            fields.update(apply_channel="email")
            stats["updated"] += 1
        Job.objects.filter(pk=job.pk).update(**fields)
    return stats
