from django.core.management.base import BaseCommand

from apps.jobs.remote_boards import import_himalayas, import_jobicy


class Command(BaseCommand):
    help = "Import remote jobs from Himalayas + Jobicy (their APIs allow it with a link back). --pages = Himalayas pages of 20."

    def add_arguments(self, parser):
        parser.add_argument("--pages", type=int, default=0, help="Himalayas pages to read (default from env, 150 / 700 with key)")

    def handle(self, *args, **o):
        self.stdout.write(str(import_himalayas(max_pages=o["pages"] or None)))
        self.stdout.write(str(import_jobicy()))
