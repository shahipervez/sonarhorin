from django.core.management.base import BaseCommand

from apps.jobs.nextjobz import import_nextjobz


class Command(BaseCommand):
    help = "Import NextJobz jobs from its public job sitemap (robots.txt respected, polite delay). Use --max to fill faster."

    def add_arguments(self, parser):
        parser.add_argument("--max", type=int, default=100000, help="job pages to read this run (default: all listed)")

    def handle(self, *args, **o):
        s = import_nextjobz(max_pages=o["max"])
        self.stdout.write(str(s))
