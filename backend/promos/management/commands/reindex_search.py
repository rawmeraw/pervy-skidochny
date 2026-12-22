"""Пересобирает поисковые индексы Store.search_text и Promo.search_text.

Индексы обновляются в save(), но bulk_update (set_titles) и правки схемы их
не трогают, поэтому после миграции и после set_titles команда нужна. Она
идемпотентна и всегда безопасна: пересчёт детерминированный.
"""

from django.core.management.base import BaseCommand

from promos.models import Promo, Store


class Command(BaseCommand):
    help = "Пересобрать поисковые индексы магазинов и промокодов"

    def handle(self, *args, **options):
        stores = list(Store.objects.all())
        for store in stores:
            store.refresh_search_text()
        Store.objects.bulk_update(stores, ["search_text"], batch_size=200)

        promos = list(Promo.objects.all())
        for promo in promos:
            promo.refresh_search_text()
        Promo.objects.bulk_update(promos, ["search_text"], batch_size=200)

        self.stdout.write(self.style.SUCCESS(
            f"проиндексировано: магазинов {len(stores)}, промокодов {len(promos)}"))
