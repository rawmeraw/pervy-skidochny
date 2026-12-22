from django.apps import AppConfig


class PromosConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "promos"
    verbose_name = "Промокоды и магазины"

    def ready(self):
        import promos.signals  # noqa: F401
