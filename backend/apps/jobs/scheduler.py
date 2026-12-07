"""Automated background scheduler for Bangladesh job scraping.

Runs periodically in a background daemon thread inside Django, keeping the
job database refreshed without blocking HTTP workers.
"""
import logging
import os
import threading
import time
from django.utils import timezone

log = logging.getLogger("sonarhorin.scheduler")

_SCHEDULER_THREAD = None
_LAST_RUN = None
_LAST_STATS = None
_IS_RUNNING = False
_LOCK = threading.Lock()
_LAST_LINKEDIN = None
_LOCK_FILE = None
PROGRESS = {}  # live progress of the import that is running now, shown in the admin dashboard

# Default interval: 60 minutes (configurable via env var AUTO_SCRAPE_INTERVAL_MINUTES)
INTERVAL_MINUTES = int(os.environ.get("AUTO_SCRAPE_INTERVAL_MINUTES", "60"))


def get_status():
    """Returns the current scheduler status for API and Admin display."""
    from apps.jobs.models import Job
    return {
        "enabled": True,
        "is_running": _IS_RUNNING,
        "interval_minutes": INTERVAL_MINUTES,
        "last_run": _LAST_RUN.isoformat() if _LAST_RUN else None,
        "last_stats": _LAST_STATS,
        "total_active_jobs": Job.objects.filter(is_active=True).count(),
        "total_internships": Job.objects.filter(is_active=True, job_type="internship").count(),
        "progress": dict(PROGRESS),
    }


def _worker_loop():
    global _LAST_RUN, _LAST_STATS, _IS_RUNNING
    # Initial warm-up delay so Django startup completes cleanly
    time.sleep(10)

    while True:
        with _LOCK:
            _IS_RUNNING = True
        try:
            from apps.jobs.ats import import_all
            log.info("Job import cycle starting (company job boards)...")
            if _first_fill_needed():
                # empty / new database: the big public sources first, so the site has thousands of jobs within the hour
                boards = _nextjobz() + _remote_boards()
                _company_upkeep()
                boards += import_all() + _feeds()
            else:
                _company_upkeep()
                boards = import_all() + _feeds() + _nextjobz() + _remote_boards()
            boards += _linkedin()
            boards += _inboxes()
            boards.append(_close_stale())
            stats = {"created": sum(b["created"] for b in boards), "updated": sum(b["updated"] for b in boards),
                     "closed": sum(b["closed"] for b in boards), "boards": boards}
            _LAST_RUN = timezone.now()
            _LAST_STATS = stats
            log.info("Job import cycle finished: %d created, %d updated, %d closed.", stats["created"], stats["updated"], stats["closed"])
        except Exception as e:
            log.error("Error in background job scraper cycle: %s", e)
        finally:
            with _LOCK:
                _IS_RUNNING = False

        # Sleep until next scheduled cycle
        time.sleep(INTERVAL_MINUTES * 60)


def _company_upkeep():
    """Find official websites for companies without one (Wikidata) and download real logos from their sites."""
    try:
        from apps.jobs.wikidata import fetch_missing_logos, fill_missing_websites
        sites = fill_missing_websites(limit=20)
        logos = fetch_missing_logos(limit=60)
        log.info("company upkeep: %s websites found, %s logos saved", len(sites), logos)
    except Exception as e:
        log.error("company upkeep failed: %s", e)


def _feeds():
    """Permitted job-site feeds (Bdjobs / NextJobz / university career offices…) — see models.JobFeed."""
    try:
        from apps.jobs.feeds import import_all_feeds
        return import_all_feeds()
    except Exception as e:
        log.error("feed import failed: %s", e)
        return []


def _first_fill_needed():
    """A new / nearly empty database (fewer than FIRST_FILL_BELOW open jobs): read the big sources in full first."""
    from apps.jobs.models import Job
    return Job.objects.filter(is_active=True).count() < int(os.environ.get("FIRST_FILL_BELOW", "300"))


def _close_stale(days=30):
    """LinkedIn search cards have no deadline: close those we haven't seen for a month so the site never shows dead jobs."""
    from datetime import timedelta

    from apps.jobs.models import Job
    n = Job.objects.filter(is_active=True, source_url__icontains="linkedin.com", deadline__isnull=True,
                           posted_at__lt=timezone.now() - timedelta(days=days)).update(is_active=False)
    return {"feed": "Stale LinkedIn jobs", "created": 0, "updated": 0, "closed": n, "error": ""}


def _nextjobz():
    """NextJobz public job sitemap (robots.txt respected) — every new job page; capped per cycle once the site is full."""
    try:
        from apps.jobs.nextjobz import import_nextjobz
        cap = 100000 if _first_fill_needed() else int(os.environ.get("NEXTJOBZ_PAGES_PER_RUN", "1500"))
        out = [import_nextjobz(max_pages=cap)]
        if not _first_fill_needed():  # older jobs: look once for the employer's "send your CV to …" address
            from apps.jobs.nextjobz import recheck_apply
            out.append(recheck_apply(max_pages=int(os.environ.get("NEXTJOBZ_RECHECK_PER_RUN", "300"))))
        return out
    except Exception as e:
        log.error("NextJobz import failed: %s", e)
        return []


_LAST_REMOTE = None


def _remote_boards():
    """Himalayas + Jobicy remote jobs — every 6 hours (their data is cached for an hour+ anyway)."""
    global _LAST_REMOTE
    if _LAST_REMOTE and (timezone.now() - _LAST_REMOTE).total_seconds() < 6 * 3600:
        return []
    try:
        from apps.jobs.remote_boards import import_himalayas, import_jobicy
        pages = 600 if _first_fill_needed() else None  # first fill: read deeper to reach MIN_OPEN_JOBS
        out = [import_himalayas(max_pages=pages), import_jobicy()]
        _LAST_REMOTE = timezone.now()
        return out
    except Exception as e:
        log.error("remote boards import failed: %s", e)
        return []


def _linkedin():
    """Every LinkedIn job in Bangladesh + remote jobs open to Bangladesh (apps/jobs/linkedin.py), hourly."""
    try:
        from apps.jobs.linkedin import import_linkedin
        return [import_linkedin()]
    except Exception as e:
        log.error("LinkedIn import failed: %s", e)
        return []


def _inboxes():
    """Jobs with no direct route yet: look for the company's recruiting inbox on its own site (apply_routes.py)."""
    try:
        from apps.jobs.apply_routes import fill_company_inboxes
        return [fill_company_inboxes(limit=int(os.environ.get("INBOX_LOOKUPS_PER_RUN", "30")))]
    except Exception as e:
        log.error("company inbox lookup failed: %s", e)
        return []


def _maybe_linkedin(stats, force=False, **kw):
    """Automatically collect latest live Bangladesh jobs and fresh vacancies."""
    global _LAST_LINKEDIN
    if os.environ.get("ENABLE_LINKEDIN_GUEST_SCRAPER", "1") == "0":
        stats["linkedin"] = "off"
        return
    # Refresh every hour by default
    min_gap = int(os.environ.get("SCRAPER_COOLDOWN_SECONDS", "3600"))
    if not force and _LAST_LINKEDIN and (timezone.now() - _LAST_LINKEDIN).total_seconds() < min_gap:
        stats["linkedin"] = "already ran recently"
        return
    from apps.jobs.scraper import run_scraper
    li = run_scraper(limit_per_query=kw.get("limit", 10), fetch_details=kw.get("fetch_details", False), queries=kw.get("queries"))
    _LAST_LINKEDIN = timezone.now()
    stats["created"] = stats.get("created", 0) + li.get("created", 0)
    stats["updated"] = stats.get("updated", 0) + li.get("updated", 0)
    stats["linkedin"] = "ran"


def start_scheduler():
    """Start the background scheduler thread if not already running."""
    global _SCHEDULER_THREAD
    # In Django dev server, autoreload creates two processes. Only run in the main child process.
    if os.environ.get("RUN_MAIN") != "true" and "gunicorn" not in os.environ.get("SERVER_SOFTWARE", ""):
        # Check if running under direct manage.py runserver
        pass

    if _SCHEDULER_THREAD is not None and _SCHEDULER_THREAD.is_alive():
        return
    # gunicorn runs several workers — only the one holding this lock imports jobs (no double requests to job sites)
    global _LOCK_FILE
    import tempfile
    try:
        import fcntl  # Linux / macOS
    except ImportError:  # Windows: runserver is a single process — no lock needed
        fcntl = None
    if fcntl:
        try:
            _LOCK_FILE = open(os.path.join(tempfile.gettempdir(), "sonarhorin-scheduler.lock"), "w")
            fcntl.flock(_LOCK_FILE, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            log.info("Job scheduler already running in another worker.")
            return

    _SCHEDULER_THREAD = threading.Thread(target=_worker_loop, daemon=True, name="JobScraperScheduler")
    _SCHEDULER_THREAD.start()
    log.info("Started background Bangladesh Job Scraper (cycle: every %d minutes).", INTERVAL_MINUTES)


def trigger_immediate_scrape(queries=None, limit=8, fetch_details=False):
    """Trigger a scrape run immediately on demand (e.g. from API or Admin)."""
    global _LAST_RUN, _LAST_STATS, _IS_RUNNING
    with _LOCK:
        _IS_RUNNING = True
    try:
        from apps.jobs.ats import import_all
        boards = import_all() + _feeds()
        stats = {"created": sum(b["created"] for b in boards), "updated": sum(b["updated"] for b in boards),
                 "closed": sum(b["closed"] for b in boards), "boards": boards}
        if queries:
            _maybe_linkedin(stats, force=True, queries=queries, limit=limit, fetch_details=fetch_details)
        else:
            for b in _linkedin() + _inboxes():
                boards.append(b)
                for k in ("created", "updated", "closed"):
                    stats[k] += b.get(k, 0)
        _LAST_RUN = timezone.now()
        _LAST_STATS = stats
        return stats
    finally:
        with _LOCK:
            _IS_RUNNING = False
