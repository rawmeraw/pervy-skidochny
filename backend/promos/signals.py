"""Сигналы: изменения контента -> очередь IndexNow.

В save() сеть не трогаем — enqueue пишет только в кэш. Flush делает импорт
в конце прогона или `manage.py flush_indexnow`.
"""
from django.db.models.signals import post_save
from django.dispatch import receiver

from . import indexnow
from .models import Promo, Store


@receiver(post_save, sender=Promo)
def promo_saved(sender, instance, **kwargs):
    # Неактивный промокод отдаёт 404 — подсказывать его поисковику не нужно.
    if instance.is_active:
        indexnow.enqueue(f"/promo/{instance.pk}/")


@receiver(post_save, sender=Store)
def store_saved(sender, instance, **kwargs):
    if instance.slug:
        indexnow.enqueue(f"/store/{instance.slug}/")
