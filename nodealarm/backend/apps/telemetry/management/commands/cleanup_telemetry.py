from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.telemetry.models import Telemetry


class Command(BaseCommand):
    help = 'Delete telemetry records older than 30 days'

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(days=30)
        deleted, _ = Telemetry.objects.filter(
            timestamp__lt=cutoff
        ).delete()
        self.stdout.write(
            self.style.SUCCESS(f'Deleted {deleted} telemetry records older than {cutoff.date()}')
        )
