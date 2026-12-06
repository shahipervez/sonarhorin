"""Import jobs from permitted job feeds (RSS 2.0, Atom, JSON Feed) — see models.JobFeed.

Each item becomes a fresher job with a link back to the original posting ("apply on <site>").
The employer is taken from the item (<company>, <author>, dc:creator, "Title at Company", "Title - Company"),
and gets the company's real site icon once its website is known. Same fresher + Bangladesh rules as the ATS importer.
"""
import hashlib
import logging
import re
import xml.etree.ElementTree as ET

from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from . import ats as A
from .models import Company, Job, JobFeed

log = logging.getLogger(__name__)
MAX_BYTES = 3_000_000
SPLIT_RX = re.compile(r"^(?P<title>.+?)\s+(?:at|@|\||—|–|-)\s+(?P<company>[^|—–-]{2,80})$")


def _local(tag):
    return tag.rsplit("}", 1)[-1].lower()


def _child(el, *names):
    for c in el:
        if _local(c.tag) in names:
            if _local(c.tag) == "link" and c.get("href"):
                return c.get("href")
            if _local(c.tag) == "author" and len(c):
                return _child(c, "name") or ""
            return (c.text or "").strip()
    return ""


def parse_xml(text):
    root = ET.fromstring(text.encode("utf-8") if isinstance(text, str) else text)
    items = [e for e in root.iter() if _local(e.tag) in ("item", "entry")]
    out = []
    for it in items:
        out.append({"id": _child(it, "guid", "id") or _child(it, "link"), "title": _child(it, "title"), "url": _child(it, "link"),
                    "html": _child(it, "description", "summary", "content", "encoded"),
                    "company": _child(it, "company", "employer", "hiringorganization", "creator", "author", "source"),
                    "location": _child(it, "location", "joblocation", "city"), "date": _child(it, "pubdate", "published", "updated", "date"),
                    "deadline": _child(it, "deadline", "validthrough", "expires")})
    return out


def parse_json(d):
    out = []
    for it in d.get("items", []):
        job = it.get("_job") or it.get("job") or {}
        authors = it.get("authors") or ([it["author"]] if it.get("author") else [])
        out.append({"id": str(it.get("id") or it.get("url")), "title": it.get("title", ""), "url": it.get("url") or it.get("external_url", ""),
                    "html": it.get("content_html") or it.get("content_text") or it.get("summary", ""),
                    "company": job.get("company") or (authors[0].get("name") if authors else ""), "location": job.get("location", ""),
                    "date": it.get("date_published", ""), "deadline": job.get("deadline", "")})
    return out


def read_feed(feed):
    st, body = A.http(feed.url, headers={"Accept": "application/feed+json, application/json, application/rss+xml, application/atom+xml, text/xml"})
    if st != 200:
        raise RuntimeError(f"Feed answered {st}")
    if isinstance(body, dict):
        return parse_json(body)
    if not isinstance(body, str) or len(body) > MAX_BYTES:
        raise RuntimeError("Feed is empty or too large")
    return parse_xml(body)


def _company_for(name, feed):
    if feed.default_company_id:
        return feed.default_company
    name = re.sub(r"\s+", " ", name or "").strip(" -|")[:140]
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


def import_feed(feed, now=None):
    now = now or timezone.now()
    stats = {"feed": feed.name, "created": 0, "updated": 0, "closed": 0, "skipped": 0, "error": ""}
    if not (feed.enabled and feed.permission_confirmed):
        stats["error"] = "Feed is off or permission is not confirmed"
        return stats
    try:
        items = read_feed(feed)
    except Exception as exc:
        feed.last_error, feed.last_run = str(exc)[:300], now
        feed.save(update_fields=["last_error", "last_run"])
        stats["error"] = feed.last_error
        return stats
    prefix = f"fd{feed.pk}:"
    seen = []
    with transaction.atomic():
        for it in items:
            title, company_name = (it["title"] or "").strip(), it["company"]
            if not company_name and (m := SPLIT_RX.match(title)):
                title, company_name = m["title"].strip(), m["company"].strip()
            company = _company_for(company_name, feed)
            text = A._text(it["html"])
            if not title or not company or not it["url"]:
                stats["skipped"] += 1
                continue
            loc = it["location"] or ""
            if loc and not A.BD_RX.search(loc) and not re.search(r"remote", loc, re.I):
                stats["skipped"] += 1
                continue
            years = A.experience_years(text)
            stated = years > 0 or bool(A.FRESHER_WORDS.search(text))
            deadline = A._date(it["deadline"]).date() if it["deadline"] else None
            if deadline and deadline < timezone.localdate():
                stats["skipped"] += 1
                continue
            ext = prefix + hashlib.sha1((it["id"] or it["url"]).encode()).hexdigest()[:24]
            seen.append(ext)
            fields = {"title": title[:160], "location": (loc or "Bangladesh")[:100], "remote": bool(re.search(r"remote", loc, re.I)),
                      "job_type": A._job_type(title, text, ""), "majors": A.infer_majors(title)[:120], "experience_max_years": years, "experience_stated": stated,
                      "description": text, "requirements": A.extract_skills(title, text),
                      "apply_channel": "email" if A.find_apply_email(text) else "portal", "apply_email": A.find_apply_email(text),
                      "apply_url": it["url"][:200], "source": "import", "source_url": it["url"][:200],
                      "posted_at": A._date(it["date"]) if it["date"] else now, "deadline": deadline, "is_active": True}
            _, created = Job.objects.update_or_create(company=company, external_id=ext, defaults=fields)
            stats["created" if created else "updated"] += 1
        stats["closed"] = Job.objects.filter(external_id__startswith=prefix, is_active=True).exclude(external_id__in=seen).update(is_active=False)
    feed.last_run, feed.last_error = now, ""
    feed.last_stats = f"{stats['created']} new · {stats['updated']} updated · {stats['closed']} closed · {stats['skipped']} skipped"
    feed.save(update_fields=["last_run", "last_error", "last_stats"])
    return stats


def import_all_feeds():
    return [import_feed(f) for f in JobFeed.objects.filter(enabled=True, permission_confirmed=True)]
