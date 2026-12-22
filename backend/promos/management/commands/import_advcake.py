from django.core.management.base import BaseCommand

from promos import indexnow
from promos.services import import_advcake, notify_search_engines


class Command(BaseCommand):
    help = "Импорт промокодов и офферов Advcake/Cakelive (CAKE_API_KEY в env)"

    def handle(self, *args, **options):
        result = import_advcake()
        notify = notify_search_engines()
        idx = indexnow.flush()
        self.stdout.write(f"ping сетей: {notify}")
        self.stdout.write(f"indexnow: {idx}")
        self.stdout.write(self.style.SUCCESS(f"Advcake: {result}"))
