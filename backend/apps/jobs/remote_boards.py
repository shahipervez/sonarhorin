"""Remote jobs from job-board APIs that officially allow showing their jobs on other job sites.

Himalayas (https://himalayas.app/api) — allowed on our own site if we: link back to Himalayas as the source, use the
  job's `applicationLink` unchanged for Apply, remove expired jobs, and never pass the jobs on to other boards /
  Google Jobs / JobPosting structured data (we don't emit any). Free API key → 10,000 requests/day
  (env HIMALAYAS_API_KEY, sent as a Bearer header); without one we stay well under the public limits.
Jobicy (https://jobicy.com/api/v2/remote-jobs) — asks for credit with a link to the source and Apply on the original URL.

What we keep: title, company, where applicants may live (shown on the card), seniority, deadline, a short excerpt and
the apply link. Only jobs open to Bangladesh (worldwide or BD listed) are kept; REMOTE_FILL_FOREIGN=1 also adds other
remote jobs while the site has fewer than MIN_OPEN_JOBS — their card says which countries they're limited to.
"""
import html
import logging
import os
import re
import time
from datetime import datetime, timedelta, timezone as dt_timezone

from django.db.models import Q
from django.utils import timezone
from django.utils.text import slugify

from . import ats as A
from .models import Company, Job

log = logging.getLogger(__name__)
HIMALAYAS = "https://himalayas.app/jobs/api"
JOBICY = "https://jobicy.com/api/v2/remote-jobs?count=100"
OPEN_TO_BD_GEO = re.compile(r"anywhere|worldwide|global|apac|asia|bangladesh|south asia", re.I)
SENIOR = re.compile(r"\b(senior|sr\.?|lead|principal|staff|head|director|vp|chief|manager)\b", re.I)


def min_open_jobs():
    return int(os.environ.get("MIN_OPEN_JOBS", "10000"))


def fill_with_foreign():
    """Remote jobs NOT open to Bangladesh ("Remote · United States only") are skipped unless REMOTE_FILL_FOREIGN=1:
    the site is for Bangladesh, so most jobs must be ones people here can actually get."""
    return os.environ.get("REMOTE_FILL_FOREIGN", "0") == "1"


def _company(name):
    name = re.sub(r"\s+", " ", html.unescape(name or "")).strip()[:140]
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


def _years(seniority, title, text):
    s = " ".join(seniority if isinstance(seniority, list) else [str(seniority or "")]).lower()
    yrs = A.experience_years(text)
    if yrs:
        return yrs, True
    if "entry" in s or "intern" in s or "junior" in s:
        return 0, True
    if "mid" in s:
        return 2, True
    if "senior" in s or "executive" in s or "director" in s or "lead" in s or SENIOR.search(title or ""):
        return 5, True
    return 0, False


def _save(ext, company_name, title, location, url, posted, deadline, excerpt, seniority, job_type_hint, stats, now):
    company = _company(company_name)
    title = html.unescape(re.sub(r"\s+", " ", title or "")).strip()[:160]
    if not company or not title or not url:
        stats["skipped"] += 1
        return
    if deadline and deadline < timezone.localdate():
        stats["skipped"] += 1
        return
    text = A._text(excerpt or "")[:1200]
    years, stated = _years(seniority, title, text)
    from .scraper import extract_skills, infer_majors
    fields = {"title": title, "location": location[:100], "remote": True, "job_type": A._job_type(title, text, job_type_hint or ""),
              "majors": infer_majors(title)[:120], "experience_max_years": min(years, 30), "experience_stated": stated,
              "description": text, "requirements": extract_skills(title, text)[:12], "apply_channel": "portal",
              "apply_url": url[:200], "source": "import", "source_url": url[:200], "posted_at": posted or now,
              "deadline": deadline, "is_active": True}
    job = Job.objects.filter(external_id=ext).first()
    if job:
        for k, v in fields.items():
            setattr(job, k, v)
        job.save()
        stats["updated"] += 1
    else:
        Job.objects.create(company=company, external_id=ext, **fields)
        stats["created"] += 1


def _restrictions(j):
    out = []
    for r in j.get("locationRestrictions") or []:
        if isinstance(r, dict):
            out.append((str(r.get("alpha2") or "").upper(), r.get("name") or r.get("alpha2") or ""))
        elif r:
            out.append(("", str(r)))
    return out


def import_himalayas(max_pages=None, fetch=A.http, sleep=time.sleep, now=None):
    """Read the newest jobs from Himalayas' browse feed (20 per page, cursor paging)."""
    now = now or timezone.now()
    stats = {"feed": "Himalayas", "created": 0, "updated": 0, "closed": 0, "skipped": 0, "scanned": 0, "error": ""}
    if os.environ.get("ENABLE_HIMALAYAS", "1") == "0":
        stats["error"] = "off (ENABLE_HIMALAYAS=0)"
        return stats
    key = os.environ.get("HIMALAYAS_API_KEY", "")
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    max_pages = max_pages or int(os.environ.get("HIMALAYAS_PAGES_PER_RUN", "700" if key else "150"))
    delay = 1.1 if key else 2.0
    fill_others = fill_with_foreign() and Job.objects.filter(is_active=True).count() < min_open_jobs()
    cursor, page = "", 0
    while page < max_pages:
        if page:
            sleep(delay)
        url = f"{HIMALAYAS}?limit=20" + (f"&cursor={cursor}" if cursor else "")
        try:
            st, body = fetch(url, headers=headers)
        except Exception as exc:
            stats["error"] = str(exc)[:200]
            break
        if st == 429:
            stats["error"] = "rate limited (429) — will continue next run"
            break
        if st != 200 or not isinstance(body, dict):
            stats["error"] = f"HTTP {st}"
            break
        jobs = body.get("jobs") or []
        page += 1
        for j in jobs:
            stats["scanned"] += 1
            restr = _restrictions(j)
            open_to_bd = not restr or any(a == "BD" or "bangladesh" in n.lower() for a, n in restr)
            if not open_to_bd and not fill_others:
                stats["skipped"] += 1
                continue
            names = [n for _, n in restr]
            where = "Remote · Worldwide" if not restr else ("Remote · " + ", ".join(names[:3]) + (" +" if len(names) > 3 else "") + ("" if open_to_bd else " only"))
            guid = str(j.get("guid") or j.get("applicationLink") or "")
            ext = "hm:" + re.sub(r"[^A-Za-z0-9]+", "-", guid.split("himalayas.app/")[-1])[-150:]
            posted = datetime.fromtimestamp(int(j["pubDate"]), tz=dt_timezone.utc) if str(j.get("pubDate", "")).isdigit() else (A._date(j["pubDate"]) if j.get("pubDate") else None)
            exp = j.get("expiryDate")
            deadline = (datetime.fromtimestamp(int(exp), tz=dt_timezone.utc).date() if str(exp or "").isdigit()
                        else (A._date(exp).date() if exp else None))
            _save(ext, j.get("companyName"), j.get("title"), where, j.get("applicationLink") or "", posted, deadline,
                  j.get("excerpt") or "", j.get("seniority"), j.get("employmentType") or "", stats, now)
        if not fill_others and stats["created"] and page % 25 == 0:
            fill_others = fill_with_foreign() and Job.objects.filter(is_active=True).count() < min_open_jobs()
        cursor = body.get("nextCursor") or ""
        if not jobs or not cursor:
            break
    stats["pages"] = page
    stats["closed"] = _close_expired("hm:")
    log.info("Himalayas: %s", stats)
    return stats


def import_jobicy(fetch=A.http, now=None):
    now = now or timezone.now()
    stats = {"feed": "Jobicy", "created": 0, "updated": 0, "closed": 0, "skipped": 0, "error": ""}
    if os.environ.get("ENABLE_JOBICY", "1") == "0":
        stats["error"] = "off (ENABLE_JOBICY=0)"
        return stats
    try:
        st, body = fetch(JOBICY)
    except Exception as exc:
        stats["error"] = str(exc)[:200]
        return stats
    if st != 200 or not isinstance(body, dict):
        stats["error"] = f"HTTP {st}"
        return stats
    fill_others = fill_with_foreign() and Job.objects.filter(is_active=True).count() < min_open_jobs()
    for j in body.get("jobs") or []:
        geo = html.unescape(str(j.get("jobGeo") or "Anywhere"))
        open_to_bd = bool(OPEN_TO_BD_GEO.search(geo))
        if not open_to_bd and not fill_others:
            stats["skipped"] += 1
            continue
        where = f"Remote · {geo}" + ("" if open_to_bd else " only")
        posted = A._date(j["pubDate"]) if j.get("pubDate") else None
        deadline = A._date(j["expiryDate"]).date() if j.get("expiryDate") else None
        _save(f"jc:{j.get('id')}", j.get("companyName"), j.get("jobTitle"), where, j.get("url") or "", posted, deadline,
              j.get("jobExcerpt") or "", j.get("jobLevel"), " ".join(j.get("jobType") or []) if isinstance(j.get("jobType"), list) else str(j.get("jobType") or ""),
              stats, now)
    stats["closed"] = _close_expired("jc:")
    return stats


def _close_expired(prefix, stale_days=45):
    """Remove expired jobs (board rule): deadline passed, or older than 45 days when the board gave no deadline."""
    old = timezone.now() - timedelta(days=stale_days)
    return (Job.objects.filter(external_id__startswith=prefix, is_active=True)
            .filter(Q(deadline__lt=timezone.localdate()) | Q(deadline__isnull=True, posted_at__lt=old)).update(is_active=False))


def import_remote_boards():
    return [import_himalayas(), import_jobicy()]
