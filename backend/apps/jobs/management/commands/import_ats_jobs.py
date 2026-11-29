from django.core.management.base import BaseCommand

from apps.jobs.ats import discover, import_all, import_company
from apps.jobs.logos import fetch_real_logo
from apps.jobs.models import Company


class Command(BaseCommand):
    help = ("Import real openings from companies' public job boards / careers pages (Greenhouse, Lever, Workable, Workday, "
            "SmartRecruiters, Ashby, Recruitee, JobPosting data, ReliefWeb) and fetch missing real logos.")

    def add_arguments(self, parser):
        parser.add_argument("--company", help="Only this company (slug)")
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
        stats = [import_company(Company.objects.get(slug=o["company"]))] if o.get("company") else import_all()
        for s in stats:
            self.stdout.write(f"{s['company']}: +{s['created']} new · {s['updated']} updated · {s['closed']} closed · "
                              f"{s['skipped']} skipped{' · ERROR ' + s['error'] if s['error'] else ''}")
        if o.get("logos"):
            got = sum(fetch_real_logo(c) for c in Company.objects.filter(logo=""))
            self.stdout.write(f"Real logos saved: {got}")
        if not stats:
            self.stdout.write("No companies with auto_import on. Set ats + ats_slug (or careers_url) + auto_import in the admin.")
