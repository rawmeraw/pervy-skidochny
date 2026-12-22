from django.core.management.base import BaseCommand

from promos.services import import_advcake


class Command(BaseCommand):
    help = "Импорт промокодов и офферов Advcake/Cakelive (CAKE_API_KEY в env)"

    def handle(self, *args, **options):
        result = import_advcake()
        self.stdout.write(self.style.SUCCESS(f"Advcake: {result}"))
