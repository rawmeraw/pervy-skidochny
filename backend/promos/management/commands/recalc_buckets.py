"""Пересчёт направлений (bucket) по действующим правилам.

Правила BUCKET_RULES/CATEGORY_BUCKETS живут в моделях, а импорт проставляет
bucket только пустым сторам — иначе правка правил не доходит до уже
импортированных магазинов. Команда применяется после изменения правил.
"""

from django.core.management.base import BaseCommand
from django.db.models import Count

from promos.models import Store, bucket_for


class Command(BaseCommand):
    help = "Пересчитать Store.bucket по текущим правилам"

    def handle(self, *args, **options):
        changed = 0
        for store in Store.objects.all():
            new = bucket_for(store.name, store.category)
            if new != store.bucket:
                old, store.bucket = store.bucket, new
                store.save(update_fields=["bucket"])
                changed += 1
                self.stdout.write(f"  {store.name}: {old} -> {new}")
        self.stdout.write(self.style.SUCCESS(f"обновлено сторов: {changed}"))
        dist = Store.objects.values("bucket").annotate(n=Count("id")).order_by("-n")
        for d in dist:
            self.stdout.write(f"  {(d['bucket'] or '(пусто)'):<26}{d['n']}")
