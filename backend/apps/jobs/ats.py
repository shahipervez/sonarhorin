"""Import jobs from companies' own public job boards — and apply to them from Sonarhorin.

Sources (all public, made for exactly this):
  greenhouse       GET https://boards-api.greenhouse.io/v1/boards/<slug>/jobs?content=true
  lever            GET https://api.lever.co/v0/postings/<slug>?mode=json
  workable         GET https://apply.workable.com/api/v1/widget/accounts/<slug>?details=true
  smartrecruiters  GET https://api.smartrecruiters.com/v1/companies/<slug>/postings   (+ one detail call per kept job)
  ashby            GET https://api.ashbyhq.com/posting-api/job-board/<slug>
  recruitee        GET https://<slug>.recruitee.com/api/offers/
  workday          POST https://<tenant>.<wdN>.myworkdayjobs.com/wday/cxs/<tenant>/<site>/jobs  (the JSON the public
                   careers site itself loads; slug = "<tenant>/<wdN>/<site>", searched for "Bangladesh")
  reliefweb        UN OCHA's official ReliefWeb jobs API — NGO / UN / development jobs in Bangladesh (needs a free
                   registered appname in RELIEFWEB_APPNAME)
  careerpage       the company's own careers page (Company.careers_url): we read the schema.org
                   JobPosting JSON-LD that companies publish so Google Jobs can list them —
                   only if robots.txt allows it.

One-click apply (application lands inside the company's own ATS, no third party):
  greenhouse  POST https://boards-api.greenhouse.io/v1/boards/<slug>/jobs/<id>   (Basic auth, company's Job Board API key)
  lever       POST https://api.lever.co/v0/postings/<slug>/<id>?key=<key>        (company's postings API key)
Both need a key the *company* creates and gives us (Company.ats_api_key). Without it a job falls back to the
assisted "portal" channel. Workable's apply API needs a partner token, so Workable jobs are always "portal".

No fake browsers, no logins, no LinkedIn (see scraper.py, off by default).
"""
import base64
import html as htmllib
import json
import logging
import os
import re
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone as dt_timezone

from django.db import transaction
from django.utils import timezone

from .models import Company, Job
from .jobpage import find_apply_email
from .scraper import clean_html_text, extract_skills, infer_job_type, infer_majors

log = logging.getLogger("sonarhorin.ats")
UA = "SonarhorinJobsBot/1.0 (+https://sonarhorin.com; jobs@sonarhorin.com)"
SUPPORTED = ("greenhouse", "lever", "workable", "smartrecruiters", "ashby", "recruitee", "workday", "careerpage", "gpcareer", "gsheet")
DIRECT_APPLY = ("greenhouse", "lever")
FRESHER_MAX_YEARS = 1
FRESHER_WORDS = re.compile(r"\bfreshers?\b|no (prior )?experience|entry[- ]level|fresh graduates?|0\s*(?:-|to)\s*1\s*years?", re.I)
BD_RX = re.compile(r"bangladesh|dhaka|chatt?ogram|chittagong|sylhet|khulna|rajshahi|gazipur|narayanganj|\bbd\b", re.I)
REMOTE_RX = re.compile(r"\bremote\b|anywhere|work from home", re.I)
EXP_RX = re.compile(r"(\d{1,2})\s*\+?\s*(?:(?:-|–|to)\s*\d{1,2}\s*)?(?:years?|yrs?)", re.I)


# --------------------------------------------------------------------------- http
def http(url, method="GET", data=None, headers=None, timeout=20):
    """Small urllib wrapper; returns (status, parsed JSON or text). Patched in tests."""
    # links copied from pages can hold non-ASCII characters ("–", Bangla) — percent-encode them, keep the URL's own syntax
    url = urllib.parse.quote(url, safe=":/?#[]@!$&'()*+,;=%~")
    req = urllib.request.Request(url, data=data, method=method, headers={"User-Agent": UA, "Accept": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode("utf-8", "replace")
            status = r.status
    except urllib.error.HTTPError as e:
        body, status = e.read().decode("utf-8", "replace"), e.code
    try:
        return status, json.loads(body)
    except ValueError:
        return status, body


def multipart(fields, files):
    """Encode multipart/form-data. files: {name: (filename, bytes, content_type)}."""
    boundary = uuid.uuid4().hex
    out = bytearray()
    for k, v in fields.items():
        if v in (None, ""):
            continue
        out += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for k, (fname, blob, ctype) in files.items():
        out += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"; filename="{fname}"\r\nContent-Type: {ctype}\r\n\r\n'.encode()
        out += blob + b"\r\n"
    out += f"--{boundary}--\r\n".encode()
    return bytes(out), f"multipart/form-data; boundary={boundary}"


# --------------------------------------------------------------------------- helpers
def experience_years(text):
    """Smallest 'N years' mentioned near the word experience (0 when none). '0-2 years' → 0."""
    best = None
    for m in EXP_RX.finditer(text or ""):
        window = text[max(0, m.start() - 80): m.end() + 80].lower()
        if "experience" in window or "exp." in window:
            n = int(m.group(1))
            best = n if best is None else min(best, n)
    return best or 0


def _date(s):
    if not s:
        return timezone.now()
    try:
        if isinstance(s, (int, float)):  # Lever: ms since epoch
            return datetime.fromtimestamp(s / 1000, tz=dt_timezone.utc)
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else timezone.make_aware(d)
    except (ValueError, OSError):
        return timezone.now()


def _text(raw):
    return clean_html_text(htmllib.unescape(raw or ""))


# --------------------------------------------------------------------------- fetchers → normalized dicts
def fetch_greenhouse(slug):
    st, d = http(f"https://boards-api.greenhouse.io/v1/boards/{urllib.parse.quote(slug)}/jobs?content=true")
    if st != 200 or not isinstance(d, dict):
        raise RuntimeError(f"Greenhouse board '{slug}' answered {st}")
    out = []
    for j in d.get("jobs", []):
        loc = (j.get("location") or {}).get("name", "")
        out.append({"external_id": f"gh:{j['id']}", "title": j.get("title", "").strip(), "location": loc,
                    "remote": bool(REMOTE_RX.search(loc)), "description": _text(j.get("content")),
                    "apply_url": j.get("absolute_url", ""), "posted_at": _date(j.get("updated_at")), "commitment": ""})
    return out


def fetch_lever(slug):
    st, d = http(f"https://api.lever.co/v0/postings/{urllib.parse.quote(slug)}?mode=json")
    if st != 200 or not isinstance(d, list):
        raise RuntimeError(f"Lever site '{slug}' answered {st}")
    out = []
    for p in d:
        cat = p.get("categories") or {}
        lists = "\n\n".join(f"{x.get('text', '')}\n{_text(x.get('content'))}" for x in p.get("lists") or [])
        out.append({"external_id": f"lv:{p['id']}", "title": p.get("text", "").strip(), "location": cat.get("location") or "",
                    "remote": p.get("workplaceType") == "remote", "description": ((p.get("descriptionPlain") or "") + "\n\n" + lists).strip(),
                    "apply_url": p.get("applyUrl") or p.get("hostedUrl", ""), "posted_at": _date(p.get("createdAt")),
                    "commitment": cat.get("commitment") or ""})
    return out


def fetch_workable(slug):
    st, d = http(f"https://apply.workable.com/api/v1/widget/accounts/{urllib.parse.quote(slug)}?details=true")
    if st != 200 or not isinstance(d, dict):
        raise RuntimeError(f"Workable account '{slug}' answered {st}")
    out = []
    for j in d.get("jobs", []):
        loc = ", ".join(x for x in (j.get("city"), j.get("state"), j.get("country")) if x)
        out.append({"external_id": f"wk:{j.get('shortcode') or j.get('code')}", "title": j.get("title", "").strip(), "location": loc,
                    "remote": bool(j.get("telecommuting")), "description": _text(j.get("description")),
                    "apply_url": j.get("application_url") or j.get("shortlink") or j.get("url", ""),
                    "posted_at": _date(j.get("published_on") or j.get("created_at")), "commitment": j.get("employment_type") or ""})
    return out


SENIOR_LEVELS = ("mid_senior_level", "director", "executive", "senior")


def fetch_smartrecruiters(slug):
    base = f"https://api.smartrecruiters.com/v1/companies/{urllib.parse.quote(slug)}/postings"
    st, d = http(f"{base}?limit=100")
    if st != 200 or not isinstance(d, dict):
        raise RuntimeError(f"SmartRecruiters company '{slug}' answered {st}")
    out = []
    for j in d.get("content", []):
        if (j.get("experienceLevel") or {}).get("id") in SENIOR_LEVELS:
            continue
        loc = j.get("location") or {}
        where = loc.get("fullLocation") or ", ".join(x for x in (loc.get("city"), loc.get("country")) if x)
        desc, url = "", f"https://jobs.smartrecruiters.com/{slug}/{j['id']}"
        if BD_RX.search(where) or loc.get("remote"):  # only pay for the detail call when the job could be kept
            st2, det = http(f"{base}/{j['id']}")
            if st2 == 200 and isinstance(det, dict):
                secs = ((det.get("jobAd") or {}).get("sections") or {})
                desc = "\n\n".join(_text((secs.get(k) or {}).get("text")) for k in ("jobDescription", "qualifications", "additionalInformation"))
                url = det.get("applyUrl") or det.get("postingUrl") or url
        out.append({"external_id": f"sr:{j['id']}", "title": (j.get("name") or "").strip(), "location": where,
                    "remote": bool(loc.get("remote")), "description": desc.strip(), "apply_url": url,
                    "posted_at": _date(j.get("releasedDate")), "commitment": (j.get("typeOfEmployment") or {}).get("label", "")})
    return out


def fetch_ashby(slug):
    st, d = http(f"https://api.ashbyhq.com/posting-api/job-board/{urllib.parse.quote(slug)}")
    if st != 200 or not isinstance(d, dict):
        raise RuntimeError(f"Ashby board '{slug}' answered {st}")
    out = []
    for j in d.get("jobs", []):
        if j.get("isListed") is False:
            continue
        locs = [j.get("location") or ""] + [x.get("location", "") for x in j.get("secondaryLocations") or []]
        loc = next((l for l in locs if BD_RX.search(l)), locs[0])
        out.append({"external_id": f"ab:{j['id']}", "title": (j.get("title") or "").strip(), "location": loc,
                    "remote": bool(j.get("isRemote")), "description": j.get("descriptionPlain") or _text(j.get("descriptionHtml")),
                    "apply_url": j.get("applyUrl") or j.get("jobUrl", ""), "posted_at": _date(j.get("publishedAt")),
                    "commitment": j.get("employmentType") or ""})
    return out


def fetch_recruitee(slug):
    st, d = http(f"https://{urllib.parse.quote(slug)}.recruitee.com/api/offers/")
    if st != 200 or not isinstance(d, dict):
        raise RuntimeError(f"Recruitee company '{slug}' answered {st}")
    out = []
    for j in d.get("offers", []):
        if j.get("status", "published") != "published":
            continue
        loc = j.get("location") or ", ".join(x for x in (j.get("city"), j.get("country")) if x)
        out.append({"external_id": f"rc:{j['id']}", "title": (j.get("title") or "").strip(), "location": loc,
                    "remote": bool(j.get("remote")), "description": _text((j.get("description") or "") + " " + (j.get("requirements") or "")),
                    "apply_url": j.get("careers_apply_url") or j.get("careers_url", ""), "posted_at": _date(j.get("published_at") or j.get("created_at")),
                    "commitment": j.get("employment_type_code") or ""})
    return out


# ---- the company's own careers page: schema.org JobPosting (JSON-LD), robots.txt respected ----
LD_RX = re.compile(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', re.I | re.S)
LINK_RX = re.compile(r'href=["\']([^"\'#]+)["\']', re.I)
JOBLINK_RX = re.compile(r"/(jobs?|careers?|vacanc(y|ies)|openings?|positions?|job[-_]postings?|job[-_]details?|jobdetails?|"
                        r"circulars?|opportunit(y|ies)|recruitment)/[^/?#]+|[?&]p=\d+$|/job[-_][\w-]+", re.I)
SKIP_LINK_RX = re.compile(r"/(about|contact|privacy|terms|login|signin|sign-in|register|category|tag|author|page/\d|feed|wp-|cdn-cgi|"
                          r"blog|news|events?|products?|services?|cart|search)\b|\.(pdf|jpe?g|png|webp|svg|zip|docx?)$|^mailto:|^tel:", re.I)
CAREER_HOST_RX = re.compile(r"(^|\.)(careers?|jobs?|recruit\w*|hire|apply)\.|\.(factorialhr|teamtailor|recruiterbox|trakstar|zohorecruit|breezy|"
                            r"bamboohr|freshteam|personio|keka|darwinbox|recruitee)\.", re.I)


def robots_allows(url):
    """True unless the site's robots.txt disallows our bot (or everyone) for this path."""
    import urllib.robotparser
    p = urllib.parse.urlsplit(url)
    st, body = http(f"{p.scheme}://{p.netloc}/robots.txt", headers={"Accept": "text/plain"})
    if st != 200 or not isinstance(body, str):
        return st != 401 and st != 403
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(body.splitlines())
    return rp.can_fetch(UA.split("/")[0], url)


def _ld_postings(html_text):
    found = []
    def walk(o):
        if isinstance(o, list):
            for x in o:
                walk(x)
        elif isinstance(o, dict):
            t = o.get("@type")
            if t == "JobPosting" or (isinstance(t, list) and "JobPosting" in t):
                found.append(o)
            for k in ("@graph", "itemListElement", "item", "hasPart"):
                if k in o:
                    walk(o[k])
    for raw in LD_RX.findall(html_text or ""):
        try:
            walk(json.loads(raw.strip(), strict=False))  # many sites put raw line breaks inside JSON strings
        except ValueError:
            continue
    return found


def _ld_location(p):
    locs = p.get("jobLocation") or []
    locs = locs if isinstance(locs, list) else [locs]
    parts = []
    for l in locs:
        a = (l or {}).get("address") or {}
        if isinstance(a, str):
            parts.append(a)
        else:
            c = a.get("addressCountry")
            c = c.get("name") if isinstance(c, dict) else c
            parts.append(", ".join(x for x in (a.get("addressLocality"), a.get("addressRegion"), c) if x))
    return "; ".join(x for x in parts if x)


def fetch_careerpage(url, max_pages=30, company_name=""):
    if not url:
        raise RuntimeError("No careers_url set")
    if not robots_allows(url):
        raise RuntimeError("robots.txt does not allow reading this careers page")
    st, page = http(url, headers={"Accept": "text/html"})
    if st != 200 or not isinstance(page, str):
        raise RuntimeError(f"Careers page answered {st}")
    from .jobpage import html_posting
    postings = [(p, url) for p in _ld_postings(page)]
    plain = []  # job pages without schema.org data, read from the page itself
    if not postings:  # listing page without JSON-LD → follow job links on the company's own site
        host = urllib.parse.urlsplit(url).netloc
        careers_host = bool(CAREER_HOST_RX.search(host + "."))
        links = []
        # the listing's own link text is often the only place the job title appears ("Executive - Analytical Development")
        labels = {}
        for href, label in CAREER_LINK_RX.findall(page):
            txt = htmllib.unescape(re.sub(r"<[^>]+>", " ", label))
            txt = re.sub(r"\s+", " ", txt).strip()
            if 3 < len(txt) <= 120:
                labels.setdefault(urllib.parse.urljoin(url, htmllib.unescape(href)).split("#")[0], txt)
        for h in LINK_RX.findall(page):
            u = urllib.parse.urljoin(url, htmllib.unescape(h)).split("#")[0]
            if urllib.parse.urlsplit(u).netloc != host or u in links or u.rstrip("/") == url.rstrip("/") or SKIP_LINK_RX.search(u):
                continue
            path = urllib.parse.urlsplit(u).path.strip("/")
            if JOBLINK_RX.search(u) or (careers_host and path and "/" not in path and len(path) > 8 and "-" in path):
                links.append(u)
        for u in links[:max_pages]:
            if not robots_allows(u):
                continue
            st, sub = http(u, headers={"Accept": "text/html"})
            if st == 200 and isinstance(sub, str):
                found = _ld_postings(sub)
                if found:
                    postings += [(p, u) for p in found]
                else:
                    hp = html_posting(u, sub, company_name)
                    if hp:
                        label = labels.get(u, "")
                        generic = (re.fullmatch(r"(careers?|jobs?|job (details?|openings?)|vacanc(y|ies)|open positions?|current openings?)",
                                                hp["title"], re.I)
                                   or (company_name and (hp["title"].lower().strip(" .") in company_name.lower()
                                                         or company_name.lower() in hp["title"].lower())))
                        if generic and label and not re.fullmatch(r"(apply( now)?|read more|details?|view( job| details)?|learn more)", label, re.I):
                            hp["title"] = label
                        if not hp["deadline"]:  # "Application Deadline: December 9, 2026" outside the main text box
                            from .jobpage import DEADLINE_RX as _DL, parse_date as _pd
                            m = _DL.search(re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", sub))))
                            hp["deadline"] = _pd(m.group(1)) if m else None
                        plain.append(hp)
    out = []
    for hp in plain:
        if hp["deadline"] and hp["deadline"] < timezone.localdate():
            continue
        out.append({"external_id": "cp:" + uuid.uuid5(uuid.NAMESPACE_URL, hp["source"]).hex[:24], "title": hp["title"],
                    "location": hp["location"], "remote": bool(REMOTE_RX.search(hp["location"])), "description": hp["description"],
                    "apply_url": hp["apply_url"], "source_url": hp["source"], "posted_at": timezone.now(), "commitment": hp["commitment"],
                    "deadline": hp["deadline"]})
    for p, src in postings:
        valid = p.get("validThrough")
        if valid and _date(valid) < timezone.now():
            continue
        loc = _ld_location(p)
        remote = p.get("jobLocationType") == "TELECOMMUTE"
        ident = p.get("identifier")
        ident = ident.get("value") if isinstance(ident, dict) else ident
        key = str(ident or p.get("url") or src or p.get("title"))
        exp = p.get("experienceRequirements")
        months = exp.get("monthsOfExperience") if isinstance(exp, dict) else None
        desc = _text(p.get("description"))
        if months:
            desc = f"Experience: {int(float(months)) // 12} years.\n\n" + desc
        etype = p.get("employmentType")
        out.append({"external_id": "cp:" + uuid.uuid5(uuid.NAMESPACE_URL, key).hex[:24], "title": htmllib.unescape(p.get("title") or "").strip(),
                    "location": loc, "remote": remote, "description": desc, "apply_url": p.get("url") or src,
                    "posted_at": _date(p.get("datePosted")), "commitment": " ".join(etype) if isinstance(etype, list) else (etype or "")})
    return out


_WORKDAY_LOCK = __import__("threading").Lock()  # one Workday site at a time, even when companies import in parallel
WORKDAY_GAP = float(os.environ.get("WORKDAY_GAP_SECONDS", "1.5"))  # pause between our requests to Workday


def _workday_http(url, sleep=None, **kw):
    """Workday answers 429 when asked too fast: wait and ask again (20 s, then 40 s), never faster than WORKDAY_GAP.
    Some tenants (e.g. Samsung) answer 429 to every automated request — after the second wait we give up until next run."""
    import time
    sleep = sleep or time.sleep
    for wait in (20, 40, None):
        sleep(WORKDAY_GAP)
        st, d = http(url, **kw)
        if st != 429 or wait is None:
            return st, d
        log.info("Workday rate limit on %s — waiting %ss", url.split("/wday/")[0], wait)
        sleep(wait)
    return st, d


def fetch_workday(slug, max_jobs=60):
    with _WORKDAY_LOCK:
        return _fetch_workday(slug, max_jobs)


def _fetch_workday(slug, max_jobs=60):
    try:
        tenant, wd, site = slug.split("/")
    except ValueError:
        raise RuntimeError("Workday slug must look like tenant/wd3/SiteName")
    host = f"https://{tenant}.{wd}.myworkdayjobs.com"
    if not robots_allows(f"{host}/{site}"):
        raise RuntimeError("robots.txt does not allow reading this Workday site")
    api = f"{host}/wday/cxs/{tenant}/{site}"
    out, offset = [], 0
    while offset < max_jobs:
        body = json.dumps({"appliedFacets": {}, "limit": 20, "offset": offset, "searchText": "Bangladesh"}).encode()
        st, d = _workday_http(f"{api}/jobs", method="POST", data=body, headers={"Content-Type": "application/json"})
        if st != 200 or not isinstance(d, dict):
            if offset == 0:
                raise RuntimeError(f"Workday site '{slug}' answered {st}")
            break
        posts = d.get("jobPostings") or []
        for j in posts:
            path = j.get("externalPath") or ""
            loc = j.get("locationsText") or ""
            desc, url, posted = "", f"{host}/{site}{path}", None
            if BD_RX.search(loc) or "location" in loc.lower():  # "2 Locations" → check the detail
                st2, det = _workday_http(f"{api}{path}")
                info = (det or {}).get("jobPostingInfo") if isinstance(det, dict) else None
                if info:
                    desc, url = _text(info.get("jobDescription")), info.get("externalUrl") or url
                    loc = ", ".join(x for x in [info.get("location")] + (info.get("additionalLocations") or []) if x) or loc
                    posted = info.get("startDate")
            out.append({"external_id": f"wd:{(j.get('bulletFields') or [path])[0]}", "title": (j.get("title") or "").strip(), "location": loc,
                        "remote": bool(REMOTE_RX.search(loc)), "description": desc, "apply_url": url, "posted_at": _date(posted),
                        "commitment": j.get("timeType") or ""})
        offset += 20
        if offset >= (d.get("total") or 0) or not posts:
            break
    return out


# ---- find where a company actually publishes jobs (run on its website / careers page) ----
ATS_PATTERNS = [
    ("workday", re.compile(r"https?://([\w-]+)\.(wd\d+)\.myworkdayjobs\.com/(?:[a-z]{2}-[A-Z]{2}/)?([\w-]+)")),
    ("greenhouse", re.compile(r"(?:boards|job-boards)(?:-api)?\.greenhouse\.io/(?:v1/boards/|embed/job_board(?:/js)?\?for=)?([\w-]+)")),
    ("lever", re.compile(r"jobs\.lever\.co/([\w.-]+)")),
    ("workable", re.compile(r"apply\.workable\.com/([\w-]+)")),
    ("smartrecruiters", re.compile(r"(?:jobs|careers)\.smartrecruiters\.com/([\w-]+)")),
    ("ashby", re.compile(r"jobs\.ashbyhq\.com/([\w.%-]+)")),
    ("recruitee", re.compile(r"https?://([\w-]+)\.recruitee\.com")),
]
# hosted job boards whose public pages we read like a careers page (their job pages carry the posting)
BOARD_PAGES = re.compile(r"https?://([\w-]+)\.(factorialhr\.com|teamtailor\.com|recruiterbox\.com|hire\.trakstar\.com|zohorecruit\.com"
                         r"|breezy\.hr|bamboohr\.com|freshteam\.com|jobs\.personio\.(?:de|com)|keka\.com|careers-page\.com)", re.I)
BOARD_PATH = {"teamtailor.com": "/jobs", "bamboohr.com": "/careers", "zohorecruit.com": "/jobs/Careers", "keka.com": "/careers"}
NOT_SLUGS = {"embed", "api", "v1", "jobs", "js", "en", "www", "careers", "career", "job", "static", "assets", "widget"}
CAREER_LINK_RX = re.compile(r'<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', re.I | re.S)
CAREER_WORD_RX = re.compile(r"career|jobs?\b|vacanc|recruit|join[- ]us|work[- ]with[- ]us|চাকরি|ক্যারিয়ার", re.I)
COMMON_PATHS = ("/careers", "/career", "/jobs", "/en/careers", "/about/careers", "/about-us/careers", "/career-opportunities")


def board_url(html_text):
    """The listing URL of a hosted job board the page links to (Factorial, Trakstar, Teamtailor, Zoho, BambooHR…)."""
    m = BOARD_PAGES.search(html_text or "")
    if not m or m.group(1).lower() in NOT_SLUGS | {"app", "help", "support", "blog"}:
        return ""
    host = f"{m.group(1)}.{m.group(2)}"
    if "recruiterbox" in host:  # Recruiterbox is now Trakstar Hire
        host = f"{m.group(1)}.hire.trakstar.com"
    return f"https://{host}{BOARD_PATH.get(m.group(2).lower(), '/')}"


def detect_ats(html_text):
    """Return (ats, slug) if the page links to a known public job board."""
    for name, rx in ATS_PATTERNS:
        for m in rx.finditer(html_text or ""):
            slug = "/".join(m.groups()) if name == "workday" else m.group(1)
            if name == "workday" or slug.lower() not in NOT_SLUGS:
                return name, slug
    return None


def discover(company):
    """Find the company's real job source from its careers URL / website. Saves and returns what it found."""
    tried, queue = set(), []
    if company.careers_url:
        queue.append(company.careers_url)
    if company.website:
        base = company.website.rstrip("/")
        queue += [base + p for p in COMMON_PATHS] + [base]
    found_page = None
    while queue and len(tried) < 12:
        url = queue.pop(0)
        if url in tried:
            continue
        tried.add(url)
        try:
            if not robots_allows(url):
                continue
            st, page = http(url, headers={"Accept": "text/html"})
        except Exception:
            continue
        if st != 200 or not isinstance(page, str):
            continue
        hit = detect_ats(page)
        board = "" if hit else board_url(url + " " + page)
        if board:
            company.ats, company.ats_slug, company.careers_url = "careerpage", "", board[:200]
            company.save(update_fields=["ats", "ats_slug", "careers_url"])
            return ("careerpage", "")
        if hit:
            company.ats, company.ats_slug = hit
            if not company.careers_url or company.careers_url not in tried:
                company.careers_url = url[:200]
            company.save(update_fields=["ats", "ats_slug", "careers_url"])
            return hit
        own = not company.website or _domain(url) == _domain(company.website) or HOSTED_BOARD_RX.search(url)
        if found_page is None and own and (_ld_postings(page) or JOBLINK_RX.search(page)) and CAREER_WORD_RX.search(url):
            found_page = url  # never another company's site (Craftsmen once got Teamtailor's own careers page)
        # follow links that look like a careers page, same site or a known ATS
        for href, label in CAREER_LINK_RX.findall(page)[:400]:
            u = urllib.parse.urljoin(url, htmllib.unescape(href))
            if CAREER_WORD_RX.search(href) or CAREER_WORD_RX.search(re.sub("<[^>]+>", "", label)):
                if u.startswith("http") and u not in tried and len(queue) < 20:
                    queue.insert(0, u)
    if found_page:
        company.ats, company.ats_slug, company.careers_url = "careerpage", "", found_page[:200]
        company.save(update_fields=["ats", "ats_slug", "careers_url"])
        return ("careerpage", "")
    return None



def fetch_gpcareer(base):
    """Grameenphone's own career portal (career.grameenphone.com) — the public job-list API its site reads."""
    base = (base or "https://career.grameenphone.com").rstrip("/")
    out, page = [], 1
    while page <= 10:
        st, d = http(f"{base}:8447/api/v1/job-list?seniority_level=&page={page}")
        if st != 200 or not isinstance(d, dict):
            raise RuntimeError(f"Grameenphone career API answered {st}")
        for j in d.get("data") or []:
            title = (j.get("job_title") or "").strip()
            dl = None
            if j.get("end_date"):
                try:
                    dl = timezone.localtime(_date(j["end_date"])).date()
                except Exception:  # noqa: BLE001
                    dl = None
            band = j.get("band") or ""
            out.append({"external_id": f"gp:{j.get('jr_number') or j['id'][:40]}", "title": title,
                        "location": f"{j.get('location_id') or 'Dhaka'}, Bangladesh", "remote": False,
                        "description": f"{title} — {j.get('organization') or ''}. Band: {band}.".strip(),
                        "apply_url": f"{base}/job/details/{j['id']}?model={j.get('model') or 'external'}",
                        "posted_at": _date(j.get("start_date") or j.get("created")), "deadline": dl,
                        "commitment": "Internship" if band.lower() == "internship" else (j.get("job_type") or "")})
        if page >= int(d.get("last_page") or 1):
            break
        page += 1
    return out


def fetch_gsheet(sheet_url):
    """Jobs a company publishes as a public Google Sheet (e.g. Anwar Group's careers table, read via opensheet.elk.sh).
    Columns used: Post/Title, Location, Department, Type, Url."""
    st, d = http(sheet_url)
    if st != 200 or not isinstance(d, list):
        raise RuntimeError(f"Job sheet answered {st}")
    out = []
    for r in d:
        g = {k.strip().lower(): (v or "").strip() for k, v in r.items() if isinstance(v, str)}
        title = g.get("post") or g.get("title") or g.get("job title") or ""
        if not title:
            continue
        loc = g.get("location") or "Dhaka"
        url = g.get("url") or g.get("link") or g.get("apply") or ""
        key = re.sub(r"[^a-z0-9]+", "-", f"{title}-{loc}".lower())[:60]
        out.append({"external_id": f"gs:{key}", "title": title, "location": f"{loc}, Bangladesh", "remote": False,
                    "description": f"{title} — {g.get('department', '')}. {g.get('type', '')}".strip(),
                    "apply_url": url, "posted_at": timezone.now(), "commitment": g.get("type", "")})
    return out


FETCHERS = {"greenhouse": fetch_greenhouse, "lever": fetch_lever, "workable": fetch_workable,
            "smartrecruiters": fetch_smartrecruiters, "ashby": fetch_ashby, "recruitee": fetch_recruitee, "workday": fetch_workday,
            "gpcareer": fetch_gpcareer, "gsheet": fetch_gsheet}
PREFIX = {"workday": "wd:", "greenhouse": "gh:", "lever": "lv:", "workable": "wk:", "smartrecruiters": "sr:", "ashby": "ab:", "recruitee": "rc:", "careerpage": "cp:", "gpcareer": "gp:", "gsheet": "gs:"}


# --------------------------------------------------------------------------- import
def _job_type(title, text, commitment):
    c = (commitment or "").lower()
    if "intern" in c:
        return "internship"
    if "part" in c:
        return "part_time"
    return infer_job_type(title, text)


FOREIGN_RX = re.compile(r"\b(india|pakistan|nepal|sri lanka|myanmar|tajikistan|afghanistan|usa|united states|united kingdom|uk\b|"
                        r"singapore|malaysia|dubai|uae|qatar|saudi|china|germany|dach|france|netherlands|denmark|finland|sweden|norway|"
                        r"canada|toronto|chicago|new york|london|bogota|colombia|peru|iquitos|mexico|brazil|australia|japan|korea|"
                        r"philippines|vietnam|indonesia|thailand|kenya|nigeria|north america|latam|emea|apac)\b", re.I)
JUNK_TITLE_RX = re.compile(r"^(why\b|how\b|what\b|faq|cookie|privacy|terms|culture|our |life at|about|benefits?|perks|"
                           r"explore|contract types?|join (us|our)|careers?\b|jobs?\b|open (positions|roles)|current openings|"
                           r"honest growth|ai accelerator|talent (community|network)|internship program$)|\?$", re.I)


def _domain(u):
    host = urllib.parse.urlsplit(u or "").netloc.lower().split(":")[0]
    host = host[4:] if host.startswith("www.") else host
    parts = host.split(".")
    return ".".join(parts[-3:]) if len(parts) > 2 and parts[-2] in ("com", "org", "net", "gov", "edu", "co", "ac") else ".".join(parts[-2:])


def _own_bd_careers(company):
    """The careers page is on the company's own site, and that site is the company's own (not a global org's country page)."""
    if (company.industry or "").upper().startswith("MNC") or not company.website or not company.careers_url:
        return False
    if urllib.parse.urlsplit(company.website).path.strip("/"):  # unicef.org/bangladesh, plan-international.org/bangladesh
        return False
    if HOSTED_BOARD_RX.search(company.careers_url):  # the company's own page on a hiring tool (DSi on app.hrythmic.com)
        return True
    return _domain(company.website) == _domain(company.careers_url)


# a hiring tool's page for one company: https://<company>.<tool>/…  (never the tool's own site: career./www./app.)
HOSTED_BOARD_RX = re.compile(r"https?://(?:app\.hrythmic\.com/recruit/openings/company/[\w-]+"
                             r"|(?!(?:www|career|careers|app|help|support|blog)\.)[\w-]+\.(?:factorialhr\.com|factorial\.com|hire\.trakstar\.com"
                             r"|teamtailor\.com|zohorecruit\.com|breezy\.hr|bamboohr\.com|keka\.com|recruitee\.com))", re.I)


def import_company(company, now=None):
    """Upsert one company's open jobs. Returns stats dict. Closes jobs that disappeared from the board."""
    now = now or timezone.now()
    stats = {"company": company.name, "created": 0, "updated": 0, "closed": 0, "skipped": 0, "error": ""}
    if company.ats == "careerpage" and (company.last_imported_at is None or company.import_error or not company.careers_url):
        try:
            discover(company)  # may switch the company to its real ATS (Workday, Greenhouse, Lever…)
        except Exception as exc:
            log.info("discovery failed for %s: %s", company, exc)
    if company.ats == "careerpage" and any(a in (company.careers_url or "") for a in Job.AGGREGATORS):
        stats["error"] = "careers_url is a job site (NextJobz / Bdjobs / LinkedIn…), not the company's own page"
        Job.objects.filter(company=company, source="import", external_id__startswith="cp:", is_active=True).update(is_active=False)
        return stats
    if company.ats == "careerpage":
        fetch, arg = (lambda u: fetch_careerpage(u, company_name=company.name)), company.careers_url
    else:
        fetch, arg = FETCHERS.get(company.ats), company.ats_slug
    if not fetch or not arg:
        stats["error"] = "No supported source / slug / careers URL set"
        return stats
    try:
        postings = fetch(arg)
    except Exception as exc:  # network, 404, bad JSON…
        log.warning("ATS import failed for %s: %s", company, exc)
        company.import_error = str(exc)[:300]
        company.save(update_fields=["import_error"])
        stats["error"] = company.import_error
        return stats

    channel = "ats" if company.ats in DIRECT_APPLY and company.ats_api_key else "portal"
    prefix = PREFIX[company.ats]
    seen = []
    with transaction.atomic():
        for p in postings:
            text = p["description"]
            in_bd = bool(BD_RX.search(p["location"])) or (p["remote"] and BD_RX.search(p["title"] + " " + p["location"]))
            if not in_bd and company.ats == "careerpage" and not p["remote"] and _own_bd_careers(company):
                # a Bangladeshi employer's own careers page that names only a plant / office ("Salna Plant") → a job here
                in_bd = not FOREIGN_RX.search(p["location"] + " " + p["title"])
            p["title"] = re.sub(r"\s+", " ", htmllib.unescape(p["title"] or "")).strip()
            if not p["title"] or (company.ats == "careerpage" and JUNK_TITLE_RX.search(p["title"])):
                stats["skipped"] += 1
                continue
            if company.bd_only and not in_bd:
                stats["skipped"] += 1
                continue
            years = experience_years(text)
            # every Bangladesh job is kept (the site has a "Fresher only" filter); say "see posting" when unknown
            stated = years > 0 or bool(FRESHER_WORDS.search(text))
            seen.append(p["external_id"])
            email = find_apply_email(text)  # "send your CV to hr@…" → direct apply by email from Sonarhorin
            fields = {
                "title": p["title"][:160], "location": (p["location"] or company.city or "Bangladesh")[:100], "remote": p["remote"],
                "job_type": _job_type(p["title"], text, p["commitment"]), "majors": infer_majors(p["title"])[:120],
                "experience_max_years": years, "experience_stated": stated, "description": text, "requirements": extract_skills(p["title"], text),
                "apply_channel": channel if channel == "ats" or not email else "email", "apply_email": email if channel != "ats" else "",
                "apply_url": p["apply_url"][:200], "source": "import", "source_url": (p.get("source_url") or p["apply_url"])[:200],
                "is_active": True,
            }
            if p.get("deadline"):
                fields["deadline"] = p["deadline"]
            # keep the first-seen date for pages that don't publish one (otherwise every run would look "new")
            job, created = Job.objects.update_or_create(company=company, external_id=p["external_id"], defaults=fields,
                                                        create_defaults={**fields, "posted_at": p["posted_at"]})
            if not created and p["external_id"].startswith(("gh:", "lv:", "wk:", "sr:", "ab:", "rc:", "wd:")) and job.posted_at != p["posted_at"]:
                Job.objects.filter(pk=job.pk).update(posted_at=p["posted_at"])
            stats["created" if created else "updated"] += 1
        stats["closed"] = (Job.objects.filter(company=company, source="import", external_id__startswith=prefix, is_active=True)
                           .exclude(external_id__in=seen).update(is_active=False))
        company.last_imported_at, company.import_error = now, ""
        company.save(update_fields=["last_imported_at", "import_error"])

    if not company.logo:
        from .logos import fetch_real_logo
        fetch_real_logo(company)
    return stats


def import_all():
    """Every company with auto_import on. Plain careers pages are crawled at most every 6 hours (be a polite bot)."""
    from datetime import timedelta

    from django.db.models import Q
    slow = timezone.now() - timedelta(hours=6)
    qs = Company.objects.filter(auto_import=True, ats__in=SUPPORTED).filter(
        Q(ats="careerpage") & (Q(careers_url__gt="") | Q(website__gt="")) | (~Q(ats="careerpage") & ~Q(ats_slug="")))
    qs = qs.exclude(ats="careerpage", last_imported_at__gt=slow, import_error="")
    from concurrent.futures import ThreadPoolExecutor, as_completed

    from django.db import close_old_connections, connection

    from . import scheduler
    companies = list(qs)
    out = []

    def one(c):  # each worker thread has its own DB connection; one broken site never stops the others
        close_old_connections()
        try:
            return import_company(c)
        except Exception as exc:  # noqa: BLE001
            return {"company": c.name, "created": 0, "updated": 0, "closed": 0, "skipped": 0, "error": str(exc)[:200]}
        finally:
            connection.close()

    # several companies at once (IMPORT_WORKERS, default 8) — each site still gets one request at a time
    with ThreadPoolExecutor(max_workers=max(1, int(os.environ.get("IMPORT_WORKERS", "8")))) as pool:
        futs = {pool.submit(one, c): c for c in companies}
        for i, fut in enumerate(as_completed(futs)):
            out.append(fut.result())
            scheduler.PROGRESS.update(source="Company career portals", done=i + 1, total=len(companies),
                                      company=futs[fut].name, saved=sum(o.get("created", 0) for o in out))
    scheduler.PROGRESS.clear()
    if os.environ.get("RELIEFWEB_APPNAME"):
        out.append(import_reliefweb())
    return out


# --------------------------------------------------------------------------- ReliefWeb (UN OCHA) — NGO / development jobs
RELIEFWEB_API = os.environ.get("RELIEFWEB_API", "https://api.reliefweb.int/v2")


def import_reliefweb(country="Bangladesh", now=None):
    """Official ReliefWeb jobs API. Keeps only '0-2 years' experience jobs; each organisation becomes a real company."""
    now = now or timezone.now()
    stats = {"company": "ReliefWeb (NGO/UN)", "created": 0, "updated": 0, "closed": 0, "skipped": 0, "error": ""}
    app = os.environ.get("RELIEFWEB_APPNAME", "")
    body = json.dumps({"filter": {"conditions": [{"field": "country.name", "value": country}, {"field": "status", "value": "published"}], "operator": "AND"},
                       "fields": {"include": ["title", "body", "source.name", "source.homepage", "url_alias", "date.created", "date.closing",
                                              "city.name", "experience.name", "type.name"]},
                       "sort": ["date.created:desc"], "limit": 200}).encode()
    st, d = http(f"{RELIEFWEB_API}/jobs?appname={urllib.parse.quote(app)}", method="POST", data=body, headers={"Content-Type": "application/json"})
    if st != 200 or not isinstance(d, dict):
        stats["error"] = f"ReliefWeb answered {st} (is RELIEFWEB_APPNAME approved?)"
        return stats
    seen = {}
    with transaction.atomic():
        for item in d.get("data", []):
            f = item.get("fields") or {}
            exp = " ".join(x.get("name", "") for x in f.get("experience") or [])
            if exp and not exp.startswith("0"):
                stats["skipped"] += 1
                continue
            closing = (f.get("date") or {}).get("closing")
            if closing and _date(closing) < now:
                stats["skipped"] += 1
                continue
            src = (f.get("source") or [{}])[0]
            name = (src.get("name") or "").strip()[:140]
            if not name:
                stats["skipped"] += 1
                continue
            company, _ = Company.objects.get_or_create(name=name, defaults={"website": (src.get("homepage") or "")[:200], "industry": "NGO / Development"})
            city = ", ".join(x.get("name", "") for x in f.get("city") or []) or country
            url = f.get("url_alias") or f"https://reliefweb.int/job/{item.get('id')}"
            ext = f"rw:{item.get('id')}"
            seen.setdefault(company.pk, []).append(ext)
            kind = " ".join(x.get("name", "") for x in f.get("type") or []).lower()
            fields = {"title": (f.get("title") or "")[:160], "location": city[:100], "remote": False,
                      "job_type": "internship" if "intern" in kind else infer_job_type(f.get("title", ""), f.get("body", "")),
                      "majors": infer_majors(f.get("title", ""), f.get("body", ""))[:120], "experience_max_years": 0 if not exp else 1,
                      "description": _text(f.get("body")), "requirements": extract_skills(f.get("title", ""), f.get("body", "")),
                      "apply_channel": "portal", "apply_url": url[:200], "source": "import", "source_url": url[:200],
                      "posted_at": _date((f.get("date") or {}).get("created")), "deadline": _date(closing).date() if closing else None, "is_active": True}
            _, created = Job.objects.update_or_create(company=company, external_id=ext, defaults=fields)
            stats["created" if created else "updated"] += 1
        stats["closed"] = Job.objects.filter(source="import", external_id__startswith="rw:", is_active=True).exclude(
            external_id__in=[e for v in seen.values() for e in v]).update(is_active=False)
    return stats


# --------------------------------------------------------------------------- one-click apply into the company's ATS
class DirectApplyError(Exception):
    pass


def _split_name(full):
    parts = (full or "").strip().split()
    return (parts[0] if parts else "Candidate"), (" ".join(parts[1:]) or "-")


def _cv_file(cv):
    cv.file.open("rb")
    try:
        blob = cv.file.read()
    finally:
        cv.file.close()
    name = cv.original_name or "cv.pdf"
    ext = name.rsplit(".", 1)[-1].lower()
    ctype = {"pdf": "application/pdf", "doc": "application/msword", "txt": "text/plain", "rtf": "application/rtf",
             "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}.get(ext, "application/octet-stream")
    return name, blob, ctype


def submit_application(job, user, cv, letter):
    """Send the application straight into the company's ATS. Returns the ATS's application id (or '')."""
    c = job.company
    ext_id = job.external_id.split(":", 1)[-1]
    if not (c.ats_api_key and cv and cv.file):
        raise DirectApplyError("Missing company key or CV")
    resume = _cv_file(cv)
    phone = getattr(user, "phone", "") or ""
    if c.ats == "greenhouse":
        first, last = _split_name(user.full_name)
        body, ctype = multipart({"first_name": first, "last_name": last, "email": user.email, "phone": phone,
                                 "cover_letter_text": letter}, {"resume": resume})
        token = base64.b64encode(f"{c.ats_api_key}:".encode()).decode()
        st, d = http(f"https://boards-api.greenhouse.io/v1/boards/{urllib.parse.quote(c.ats_slug)}/jobs/{ext_id}", "POST", body,
                     {"Content-Type": ctype, "Authorization": f"Basic {token}"})
        if st not in (200, 201):
            raise DirectApplyError(f"Greenhouse said {st}: {str(d)[:160]}")
        return str((d or {}).get("id", "")) if isinstance(d, dict) else ""
    if c.ats == "lever":
        body, ctype = multipart({"name": user.full_name, "email": user.email, "phone": phone, "comments": letter,
                                 "source": "Sonarhorin"}, {"resume": resume})
        st, d = http(f"https://api.lever.co/v0/postings/{urllib.parse.quote(c.ats_slug)}/{ext_id}?key={urllib.parse.quote(c.ats_api_key)}",
                     "POST", body, {"Content-Type": ctype})
        if st != 200 or not (isinstance(d, dict) and d.get("ok")):
            raise DirectApplyError(f"Lever said {st}: {str(d)[:160]}")
        return str(d.get("applicationId", ""))
    raise DirectApplyError(f"Direct apply isn't available for {c.ats}")
