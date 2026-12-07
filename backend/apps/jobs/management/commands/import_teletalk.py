from django.core.management.base import BaseCommand

from apps.jobs.teletalk import import_teletalk


class Command(BaseCommand):
    help = "Import open government job circulars from Alljobs by Teletalk (official govt recruitment site)."

    def handle(self, *args, **o):
        self.stdout.write(str(import_teletalk()))
