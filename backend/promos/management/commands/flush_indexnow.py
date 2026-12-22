from django.core.management.base import BaseCommand

from promos import indexnow
from promos.models import Promo, Store


class Command(BaseCommand):
    help = "Отправить накопленную очередь IndexNow (Яндекс/Bing)."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=None)
        parser.add_argument(
            "--all",
            action="store_true",
            help="сначала поставить в очередь все активные /promo/ и /store/ URL",
        )

    def handle(self, *args, **options):
        if options["all"]:
            added = indexnow.enqueue("/")
            added += indexnow.enqueue([f"/promo/{p.id}/" for p in Promo.objects.filter(is_active=True).only("id")])
            added += indexnow.enqueue(
                [f"/store/{s.slug}/" for s in Store.objects.filter(promos__is_active=True).distinct().only("slug")]
            )
            self.stdout.write(f"в очередь добавлено: {added}")
        result = indexnow.flush(limit=options["limit"])
        self.stdout.write(str(result))
