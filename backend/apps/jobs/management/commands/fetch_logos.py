"""python manage.py fetch_logos [--all] — find official websites (Wikidata) and download real logos now."""
from django.core.management.base import BaseCommand

from apps.jobs.wikidata import fetch_missing_logos, fill_missing_websites


class Command(BaseCommand):
    help = "Download every company's real logo from its own website (stored in the DB)."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=1000)

    def handle(self, *a, limit=1000, **kw):
        sites = fill_missing_websites(limit=limit)
        self.stdout.write(f"Official websites found: {len(sites)}")
        n = fetch_missing_logos(limit=limit)
        self.stdout.write(self.style.SUCCESS(f"Real logos saved: {n}"))
