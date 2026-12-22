from django.core.management.base import BaseCommand

from promos.services import import_admitad


class Command(BaseCommand):
    help = ("Импорт купонов Admitad из личного экспорт-фида (ADMITAD_EXPORT_URL в .env). "
            "В фиде есть и код, и трекинг-ссылка; REST /coupons/ их не отдаёт, а scope "
            "links приложению не выдан. Ограничение на кампанию — чтобы AliExpress с его "
            "десятками купонов не занял всю витрину.")

    def add_arguments(self, parser):
        parser.add_argument("--per-campaign", type=int, default=8,
                            help="максимум карточек на одну кампанию (по умолчанию 8)")

    def handle(self, *args, **options):
        result = import_admitad(per_campaign=options["per_campaign"])
        self.stdout.write(self.style.SUCCESS(f"Admitad: {result}"))
