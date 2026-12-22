from django.core.management.base import BaseCommand

from promos.services import import_admitad


class Command(BaseCommand):
    help = "Импорт купонов Admitad (ADMITAD_CLIENT_ID/SECRET в env, scope=coupons)"

    def handle(self, *args, **options):
        result = import_admitad()
        self.stdout.write(self.style.SUCCESS(f"Admitad: {result}"))
