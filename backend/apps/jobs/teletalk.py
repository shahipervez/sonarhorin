"""Government job circulars from Alljobs by Teletalk (alljobs.teletalk.com.bd) — the official site where Bangladesh
government offices publish recruitment and take applications.

* Read through the public JSON its own website uses: the organisation list, then each organisation's open circulars.
* Only facts are kept (post, office, vacancies, deadline, advertisement link). "Apply" opens the office's official
  Teletalk application site, where candidates apply (and pay the fee) as usual.
* Each office becomes a company with industry "Government", so these jobs land in the Govt Jobs galaxy.
* Circulars that leave the list or pass their deadline are closed. Turn the source off with ENABLE_TELETALK=0.
"""
import logging
import os
import re
import time
from datetime import datetime

from django.utils import timezone
from django.utils.text import slugify

from . import ats as A
from .models import Company, Job

log = logging.getLogger(__name__)
SITE = "https://alljobs.teletalk.com.bd"
API = f"{SITE}/api/v1/govt-jobs"
PREFIX = "tt:"
GAP = 0.5  # seconds between requests


def enabled():
    return os.environ.get("ENABLE_TELETALK", "1") != "0"


def _dt(s):
    if not s:
        return None
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else timezone.make_aware(d)
    except ValueError:
        return None


def _office(org):
    """The government office as a Company (matched by name; created the first time)."""
    name = re.sub(r"\s+", " ", org.get("name") or "").strip()[:140]
    if not name:
        return None
    c = Company.objects.filter(name__iexact=name).first()
    if c:
        if not c.industry:
            Company.objects.filter(pk=c.pk).update(industry="Government")
        return c
    base = slugify(name)[:150] or "govt-office"
    slug, n = base, 2
    while Company.objects.filter(slug=slug).exists():
        slug, n = f"{base}-{n}", n + 1
    site = (org.get("website") or "").strip()
    if site and not site.startswith("http"):
        site = "https://" + site
    return Company.objects.create(name=name, slug=slug, industry="Government", city="Bangladesh",
                                  website=site[:200] if site.startswith("http") else "", ats="other")


def import_teletalk(fetch=A.http, sleep=time.sleep, now=None):
    now = now or timezone.now()
    stats = {"source": "Teletalk govt jobs", "created": 0, "updated": 0, "closed": 0, "skipped": 0, "error": ""}
    if not enabled():
        stats["error"] = "off (ENABLE_TELETALK=0)"
        return stats
    orgs, page = [], 1
    while page <= 20:
        st, d = fetch(f"{API}/org-list?page={page}&limit=20")
        if st != 200 or not isinstance(d, dict):
            stats["error"] = f"organisation list answered {st}"
            return stats
        batch = d.get("govtOrgJobs") or []
        orgs += batch
        if not batch or len(orgs) >= int(d.get("count") or 0):
            break
        page += 1
        sleep(GAP)
    seen = []
    today = timezone.localdate()
    for org in orgs:
        sleep(GAP)
        try:
            st, d = fetch(f"{API}/list?orgId={int(org['id'])}&skipLimit=YES")
        except Exception as exc:  # noqa: BLE001 — one office failing must not stop the rest
            log.info("teletalk org %s failed: %s", org.get("id"), exc)
            continue
        if st != 200 or not isinstance(d, dict):
            continue
        company = _office(org)
        if not company:
            continue
        for j in d.get("govtJobs") or []:
            title = re.sub(r"\s+", " ", j.get("job_title") or "").strip()
            bn = re.sub(r"[\[\]\s]+", " ", j.get("job_title_bn") or "").strip()
            deadline_dt = _dt(j.get("deadline_date"))
            deadline = timezone.localtime(deadline_dt).date() if deadline_dt else None
            apply_url = (j.get("application_site") or "").strip()
            if not title or (deadline and deadline < today):
                stats["skipped"] += 1
                continue
            ext = f"{PREFIX}{j['id']}"
            seen.append(ext)
            vac = str(j.get("vacancy") or "").lstrip("0")
            page_url = f"{SITE}/jobs/government/{org['id']}?jobId={j['id']}"
            label = f"{title} ({bn})" if bn and bn.lower() != title.lower() else title
            fields = {
                "title": label[:160], "location": "Bangladesh", "remote": False, "job_type": "full_time",
                "majors": "", "experience_max_years": 0, "experience_stated": False,
                "description": (f"Government circular — {company.name}. "
                                + (f"Vacancies: {vac}. " if vac else "")
                                + "Apply on the office's official Teletalk site; read the circular for age limit, "
                                  "qualification and fee."),
                "requirements": [], "apply_channel": "portal",
                "apply_url": (apply_url if apply_url.startswith("http") else page_url)[:200],
                "source": "import", "source_url": page_url[:200], "deadline": deadline, "is_active": True,
            }
            job, created = Job.objects.update_or_create(company=company, external_id=ext, defaults=fields,
                                                        create_defaults={**fields, "posted_at": _dt(j.get("published_date")) or now})
            stats["created" if created else "updated"] += 1
    if orgs:  # only close when the list was read — a network failure must not empty the Govt galaxy
        stats["closed"] = (Job.objects.filter(external_id__startswith=PREFIX, is_active=True)
                           .exclude(external_id__in=seen).update(is_active=False))
    return stats
