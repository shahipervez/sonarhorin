"""LinkedIn jobs in Bangladesh (and remote jobs open to Bangladesh), read from LinkedIn's public guest job pages.

How a run works (every hour from scheduler.py, ENABLE_LINKEDIN_GUEST_SCRAPER=0 turns it off):
  * search   jobs-guest/.../seeMoreJobPostings/search?location=Bangladesh — paged until LinkedIn has no more.
             New database → the past month, split by experience level so each slice stays under LinkedIn's
             1,000-result cap. After that → only the past 24 h (every new job, run after run).
             A second pass with f_WT=2 marks the remote ones.
  * details  jobs-guest/.../jobPosting/<id> for each new job: description, seniority, employment type, whether it
             is closed, and the employer's own "Apply on company website" link.
  * apply    see apply_routes.route(): e-mail in the posting → apply by e-mail from Sonarhorin; the employer's own
             page → candidate submits there with the packet Sonarhorin prepared; LinkedIn-only ("Easy Apply")
             jobs stay hidden until the company's recruiting inbox is found.
Polite by design: one request at a time, 2.5 s (± jitter) apart, capped per run, and the run stops at the first
429/999 ("slow down") answer and carries on next hour.

Note: LinkedIn's User Agreement does not allow automated collection. The owner chose to run this; set
ENABLE_LINKEDIN_GUEST_SCRAPER=0 to stop it at any time.
"""
import html
import logging
import os
import random
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

from django.utils import timezone
from django.utils.text import slugify

from . import apply_routes as R
from .models import Company, Job

log = logging.getLogger("sonarhorin.linkedin")
SEARCH = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
DETAIL = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{}"
PREFIX = "bd_li_"
MAX_START = 1000  # LinkedIn never pages past ~1,000 results for one search
BLOCKED = (429, 999, 403)

CARD_RX = re.compile(r"<li[^>]*>(.*?)</li>", re.S)
TITLE_RX = re.compile(r'<h3[^>]*class=["\'][^"\']*base-search-card__title[^"\']*["\'][^>]*>(.*?)</h3>', re.S)
COMPANY_RX = re.compile(r'<h4[^>]*class=["\'][^"\']*base-search-card__subtitle[^"\']*["\'][^>]*>(.*?)</h4>', re.S)
LOCATION_RX = re.compile(r'<span[^>]*class=["\'][^"\']*job-search-card__location[^"\']*["\'][^>]*>(.*?)</span>', re.S)
URN_RX = re.compile(r'urn:li:jobPosting:(\d+)')
VIEW_ID_RX = re.compile(r"/jobs/view/[^\"'?]*?-?(\d{6,})")
HREF_RX = re.compile(r'href=["\'](https?://[^"\']*/jobs/view/[^"\']+)["\']')
TIME_RX = re.compile(r'<time[^>]*datetime=["\']([^"\']+)["\']')
TAG_RX = re.compile(r"<[^>]+>")

DESC_RX = re.compile(r'show-more-less-html__markup[^>]*>(.*?)</div>\s*<button', re.S)
DESC_RX2 = re.compile(r'show-more-less-html__markup[^>]*>(.*?)</div>', re.S)
CRITERIA_RX = re.compile(r'job-criteria-subheader[^>]*>\s*(.*?)\s*</h3>\s*<span[^>]*>\s*(.*?)\s*</span>', re.S)
APPLY_URL_RX = re.compile(r'id=["\']applyUrl["\'][^>]*>\s*<!--\s*"([^"]+)"', re.S)
CLOSED_RX = re.compile(r"closed-job|No longer accepting applications", re.I)
TOPCARD_COMPANY_RX = re.compile(r'topcard__org-name-link[^>]*>(.*?)</a>', re.S)

SENIORITY_YEARS = {"internship": 0, "entry level": 0, "associate": 2, "mid-senior level": 3, "director": 8, "executive": 10}
USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
]


def enabled():
    return os.environ.get("ENABLE_LINKEDIN_GUEST_SCRAPER", "1") != "0"


def _env_int(name, default):
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def http_get(url, timeout=15):
    """(status, text). Never raises for HTTP errors — the caller reads 429/999 as 'stop for now'."""
    req = urllib.request.Request(url, headers={"User-Agent": random.choice(USER_AGENTS), "Accept-Language": "en-US,en;q=0.9",
                                               "Accept": "text/html,application/xhtml+xml,*/*;q=0.8"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, ""


def _clean(s):
    return re.sub(r"\s+", " ", html.unescape(TAG_RX.sub(" ", s or ""))).strip()


def search_url(start=0, **filters):
    q = {"keywords": filters.pop("keywords", ""), "location": filters.pop("location", "Bangladesh"), "sortBy": "DD", "start": start}
    q.update({k: v for k, v in filters.items() if v not in (None, "")})
    return SEARCH + "?" + urllib.parse.urlencode(q)


def parse_search(page):
    """Job cards from one guest search page → [{id, title, company, location, link, posted}]."""
    out = []
    for c in CARD_RX.findall(page or ""):
        t = TITLE_RX.search(c)
        if not t:
            continue
        m = URN_RX.search(c)
        link_m = HREF_RX.search(c)
        link = html.unescape(link_m.group(1)).split("?")[0] if link_m else ""
        jid = m.group(1) if m else ((VIEW_ID_RX.search(link) or [None, None])[1] if link else None)
        if not jid:
            continue
        posted = None
        if (tm := TIME_RX.search(c)):
            try:
                posted = timezone.make_aware(datetime.strptime(tm.group(1)[:10], "%Y-%m-%d"))
            except ValueError:
                posted = None
        co = COMPANY_RX.search(c)
        loc = LOCATION_RX.search(c)
        out.append({"id": jid, "title": _clean(t.group(1))[:160], "company": _clean(co.group(1) if co else "")[:140],
                    "location": _clean(loc.group(1) if loc else ""), "link": link or f"https://www.linkedin.com/jobs/view/{jid}",
                    "posted": posted})
    return out


def employer_apply_url(raw):
    """LinkedIn's externalApply redirect → the employer's own URL ('' when it isn't one)."""
    raw = html.unescape(raw or "").strip()
    if not raw:
        return ""
    qs = urllib.parse.parse_qs(urllib.parse.urlsplit(raw).query)
    url = (qs.get("url") or [""])[0] if "linkedin.com" in raw else raw
    url = urllib.parse.unquote(url) if url.startswith("http%3A") or url.startswith("https%3A") else url
    return url if url.startswith("http") and not R.is_aggregator(url) else ""


def parse_detail(page):
    """Facts from one guest job page."""
    from .jobpage import html_to_text
    m = DESC_RX.search(page or "") or DESC_RX2.search(page or "")
    desc = html_to_text(m.group(1)) if m else ""
    criteria = {_clean(k).lower(): _clean(v) for k, v in CRITERIA_RX.findall(page or "")}
    a = APPLY_URL_RX.search(page or "")
    co = TOPCARD_COMPANY_RX.search(page or "")
    return {"description": desc[:8000], "seniority": criteria.get("seniority level", ""),
            "employment_type": criteria.get("employment type", ""), "function": criteria.get("job function", ""),
            "employer_url": employer_apply_url(a.group(1)) if a else "", "offsite": bool(a),
            "closed": bool(CLOSED_RX.search(page or "")), "company": _clean(co.group(1)) if co else ""}


def years_for(seniority, title, text):
    """(years, stated): the posting's own 'N years' first, then LinkedIn's seniority level."""
    from .ats import experience_years
    yrs = experience_years(text)
    if yrs:
        return min(yrs, 30), True
    s = (seniority or "").strip().lower()
    if s in SENIORITY_YEARS:
        return SENIORITY_YEARS[s], True
    if re.search(r"\b(intern|internship|trainee|fresher|graduate)\b", title or "", re.I):
        return 0, True
    return 0, False


def job_type_for(employment_type, seniority, title, text):
    from .scraper import infer_job_type
    e, s = (employment_type or "").lower(), (seniority or "").lower()
    if "intern" in e or s == "internship":
        return "internship"
    if "part" in e:
        return "part_time"
    return infer_job_type(title, "")


def tidy_location(loc, remote):
    parts = [p.strip() for p in re.split(r",", loc or "") if p.strip() and p.strip().lower() != "bangladesh"]
    parts = list(dict.fromkeys(parts))
    where = ", ".join(parts) or "Bangladesh"
    if remote:
        return f"Remote · {where}" if where != "Bangladesh" else "Remote · Bangladesh"
    return where[:100]


def _company(name):
    name = re.sub(r"\s+", " ", name or "").strip()[:140]
    if not name:
        return None
    c = Company.objects.filter(name__iexact=name).first()
    if c:
        return c
    base = slugify(name)[:150] or "company"
    slug, n = base, 2
    while Company.objects.filter(slug=slug).exists():
        slug, n = f"{base}-{n}", n + 1
    return Company.objects.create(name=name, slug=slug, industry="")


def first_fill_needed():
    return Job.objects.filter(external_id__startswith=PREFIX, is_active=True).count() < _env_int("LINKEDIN_FIRST_FILL_BELOW", 300)


def plan(first_fill):
    """The searches for one run: [(filters, remote)]."""
    if first_fill:  # past month, one slice per experience level (each slice < 1,000 results)
        return ([({"f_TPR": "r2592000", "f_E": str(e)}, False) for e in range(1, 7)]
                + [({"f_TPR": "r2592000", "f_WT": "2"}, True)])
    return [({"f_TPR": "r86400"}, False), ({"f_TPR": "r86400", "f_WT": "2"}, True)]


def save_card(card, remote, stats, now):
    ext = PREFIX + card["id"]
    job = Job.objects.filter(external_id=ext).first()
    if job:
        changed = []
        if remote and not job.remote:
            job.remote, job.location = True, tidy_location(card["location"], True)
            changed += ["remote", "location"]
        if not job.is_active and job.apply_checked_at is None:
            job.is_active = True
            changed.append("is_active")
        if changed:
            job.save(update_fields=changed)
            stats["updated"] += 1
        return job
    company = _company(card["company"])
    if not company or not card["title"]:
        stats["skipped"] += 1
        return None
    from .scraper import infer_majors
    remote = remote or bool(re.search(r"\bremote\b", f"{card['location']} {card['title']}", re.I))
    fields = {"title": card["title"], "location": tidy_location(card["location"], remote), "remote": remote,
              "job_type": job_type_for("", "", card["title"], ""), "majors": infer_majors(card["title"])[:120],
              "experience_max_years": 0, "experience_stated": False, "description": "", "requirements": [],
              "source": "import", "source_url": card["link"][:200], "posted_at": card["posted"] or now, "is_active": True,
              **R.route(company, "", "", card["link"])}
    stats["created"] += 1
    return Job.objects.create(company=company, external_id=ext, **fields)


def apply_detail(job, info, now):
    """Fill a job from its detail page. Returns 'closed' or 'updated'."""
    from .scraper import extract_skills
    if info["closed"]:
        Job.objects.filter(pk=job.pk).update(is_active=False, apply_checked_at=now)
        return "closed"
    text = info["description"]
    years, stated = years_for(info["seniority"], job.title, text)
    fields = {"description": text, "requirements": extract_skills(job.title, text)[:12],
              "experience_max_years": years, "experience_stated": stated,
              "job_type": job_type_for(info["employment_type"], info["seniority"], job.title, text), "apply_checked_at": now}
    if job.apply_channel not in ("partner", "ats"):
        fields.update(R.route(job.company, text, info["employer_url"], job.source_url or job.apply_url))
    Job.objects.filter(pk=job.pk).update(**fields)
    return "updated"


def import_linkedin(max_pages=None, max_details=None, fetch=None, sleep=time.sleep, now=None, first_fill=None):
    """One run: search (paged), save new cards, then read details for jobs that don't have them yet."""
    now = now or timezone.now()
    fetch = fetch or http_get
    stats = {"feed": "LinkedIn", "created": 0, "updated": 0, "closed": 0, "skipped": 0, "listed": 0, "pages": 0,
             "details": 0, "error": ""}
    if not enabled():
        stats["error"] = "off (ENABLE_LINKEDIN_GUEST_SCRAPER=0)"
        return stats
    first_fill = first_fill_needed() if first_fill is None else first_fill
    max_pages = max_pages or _env_int("LINKEDIN_PAGES_PER_RUN", 400 if first_fill else 60)
    max_details = max_details if max_details is not None else _env_int("LINKEDIN_DETAILS_PER_RUN", 600 if first_fill else 250)
    delay = float(os.environ.get("LINKEDIN_DELAY_SECONDS", "2.5"))
    calls = 0

    def wait():
        nonlocal calls
        if calls:
            sleep(delay + random.uniform(0, delay / 2))
        calls += 1

    from . import scheduler
    blocked = False
    seen = set()
    for filters, remote in plan(first_fill):
        start = 0
        while start < MAX_START and stats["pages"] < max_pages:
            wait()
            try:
                st, page = fetch(search_url(start, **filters))
            except Exception as exc:
                stats["error"] = str(exc)[:200]
                break
            if st in BLOCKED:
                stats["error"] = f"LinkedIn answered {st} (slow down) — continues next run"
                blocked = True
                break
            if st != 200:
                break
            cards = parse_search(page)
            stats["pages"] += 1
            if not cards:
                break
            for card in cards:
                if card["id"] in seen and not remote:
                    continue
                seen.add(card["id"])
                stats["listed"] += 1
                save_card(card, remote, stats, now)
            scheduler.PROGRESS.update(source="LinkedIn search", done=stats["pages"], total=max_pages, saved=stats["created"])
            start += len(cards)
        if blocked or stats["pages"] >= max_pages:
            break

    # details for every job we only know from its search card (newest first)
    if not blocked:
        todo = list(Job.objects.filter(external_id__startswith=PREFIX, is_active=True, apply_checked_at__isnull=True)
                    .select_related("company").order_by("-posted_at")[:max_details])
        for i, job in enumerate(todo, 1):
            wait()
            try:
                st, page = fetch(DETAIL.format(job.external_id[len(PREFIX):]))
            except Exception:
                continue
            if st in BLOCKED:
                stats["error"] = f"LinkedIn answered {st} on job pages — continues next run"
                break
            if st in (404, 410):
                Job.objects.filter(pk=job.pk).update(is_active=False, apply_checked_at=now)
                stats["closed"] += 1
                continue
            if st != 200 or not page:
                continue
            stats["details"] += 1
            if apply_detail(job, parse_detail(page), now) == "closed":
                stats["closed"] += 1
            scheduler.PROGRESS.update(source="LinkedIn job pages", done=i, total=len(todo), saved=stats["details"])
    scheduler.PROGRESS.clear()
    log.info("LinkedIn: %s", stats)
    return stats
