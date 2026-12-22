"""Применяет витринные названия брендов из promos/store_titles.py.

Импорт трогает Store.name (=домен из сети) и description, но не Store.title —
иначе он затирал бы ручную курацию. Команда идемпотентна, применяется после
импорта и после того, как в словарь добавили новые магазины.
"""

from django.core.management.base import BaseCommand

from promos.models import Store
from promos.store_titles import STORE_TITLES


class Command(BaseCommand):
    help = "Проставить Store.title по словарю витринных названий брендов"

    def add_arguments(self, parser):
        parser.add_argument("--report", action="store_true",
                            help="только показать, у каких активных магазинов нет названия")

    def handle(self, *args, **options):
        stores = list(Store.objects.all())
        if options["report"]:
            live = [s for s in stores if s.promos.filter(is_active=True).exists()]
            unknown = sorted(s.name for s in live if not s.title)
            self.stdout.write(f"активных магазинов: {len(live)}, без названия: {len(unknown)}")
            for n in unknown:
                self.stdout.write(f"  {n}")
            return

        # Регистр имени от сети нестабилен («BUNGLY» в одном фиде, «Bungly» в
        # другом), а словарь описывает бренд, а не написание сети: сопоставляем
        # без учёта регистра.
        wanted = {k.lower(): v for k, v in STORE_TITLES.items()}
        objs = []
        for store in stores:
            want = wanted.get(store.name.lower())
            if want and store.title != want:
                store.title = want
                store.refresh_search_text()
                objs.append(store)
        Store.objects.bulk_update(objs, ["title", "search_text"], batch_size=200)

        live = [s for s in stores if s.promos.filter(is_active=True).exists()]
        named = sum(1 for s in live if s.title or s.name.lower() in wanted)
        self.stdout.write(self.style.SUCCESS(
            f"обновлено: {len(objs)} | известных названий в словаре: {len(STORE_TITLES)} | "
            f"покрыто активных магазинов: {named}/{len(live)}"))
        missing = sorted({s.name for s in live if not s.title and s.name.lower() not in wanted})
        if missing:
            self.stdout.write(self.style.WARNING(
                f"нет в словаре ({len(missing)}): {', '.join(missing[:15])}"))
