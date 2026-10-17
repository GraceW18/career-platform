from django.core.management.base import BaseCommand
from candidates.services import refresh_searches


class Command(BaseCommand):
    help = "Reconcile saved candidate searches after bulk imports or updates."

    def handle(self, *args, **options):
        refresh_searches()
        self.stdout.write(self.style.SUCCESS("Saved candidate searches refreshed."))
