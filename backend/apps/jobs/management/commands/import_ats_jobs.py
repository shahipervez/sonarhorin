from concurrent.futures import ThreadPoolExecutor, as_completed

from django.core.management.base import BaseCommand
from django.db import close_old_connections, connection

from apps.jobs.ats import discover, import_all, import_company
from apps.jobs.logos import fetch_real_logo
from apps.jobs.models import Company


def _one(pk):
    """Import one company in a worker thread (each thread has its own DB connection)."""
    close_old_connections()
    try:
        c = Company.objects.get(pk=pk)
        try:
            return import_company(c)
        except Exception as exc:  # noqa: BLE001 — one broken site must not stop the others
            return {"company": c.name, "created": 0, "updated": 0, "closed": 0, "skipped": 0, "error": str(exc)[:200]}
    finally:
        connection.close()


class Command(BaseCommand):
    help = ("Import real openings from companies' public job boards / careers pages (Greenhouse, Lever, Workable, Workday, "
            "SmartRecruiters, Ashby, Recruitee, JobPosting data, ReliefWeb) and fetch missing real logos.")

    def add_arguments(self, parser):
        parser.add_argument("--company", help="Only this company (slug)")
        parser.add_argument("--slugs", help="Only these companies: comma-separated slugs, or @file with one slug per line")
        parser.add_argument("--workers", type=int, default=1, help="Companies checked at the same time (default 1)")
        parser.add_argument("--discover", action="store_true", help="Re-detect every company's job source and print it (no import)")
        parser.add_argument("--logos", action="store_true", help="Also fetch real logos for every company that has none")

    def handle(self, *a, **o):
        if o.get("discover"):
            qs = Company.objects.filter(auto_import=True)
            if o.get("company"):
                qs = qs.filter(slug=o["company"])
            for c in qs:
                try:
                    hit = discover(c)
                except Exception as exc:  # noqa: BLE001
                    hit = f"error: {exc}"
                self.stdout.write(f"{c.name:45} → {hit or 'nothing found — set careers_url / ats in the admin'}  {c.careers_url}")
            return
        if o.get("slugs"):
            raw = o["slugs"]
            slugs = open(raw[1:]).read().split() if raw.startswith("@") else [s.strip() for s in raw.split(",")]
            pks = list(Company.objects.filter(slug__in=[s for s in slugs if s]).values_list("pk", flat=True))
            Company.objects.filter(pk__in=pks).update(auto_import=True)
            stats = []
            with ThreadPoolExecutor(max_workers=max(1, o["workers"])) as pool:
                for fut in as_completed([pool.submit(_one, pk) for pk in pks]):
                    s = fut.result()
                    stats.append(s)
                    self._line(s)
            total = sum(s["created"] + s["updated"] for s in stats)
            self.stdout.write(f"== {len(stats)} companies, {total} open jobs found, "
                              f"{sum(1 for s in stats if s['error'])} with errors")
            return
        stats = [import_company(Company.objects.get(slug=o["company"]))] if o.get("company") else import_all()
        for s in stats:
            self._line(s)
        if o.get("logos"):
            got = sum(fetch_real_logo(c) for c in Company.objects.filter(logo=""))
            self.stdout.write(f"Real logos saved: {got}")
        if not stats:
            self.stdout.write("No companies with auto_import on. Set ats + ats_slug (or careers_url) + auto_import in the admin.")

    def _line(self, s):
        self.stdout.write(f"{s['company']}: +{s['created']} new · {s['updated']} updated · {s['closed']} closed · "
                          f"{s['skipped']} skipped{' · ERROR ' + s['error'] if s['error'] else ''}", ending="\n")
        self.stdout.flush()
