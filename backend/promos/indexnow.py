"""IndexNow: мгновенное уведомление Яндекса и Bing об изменении страниц.

Сигналы моделей складывают URL в очередь в кэше; `flush()` отправляет батч.
Вызывается в конце импорта (там же меняется витрина) и командой
`manage.py flush_indexnow` для ручного прогрева. Без INDEXNOW_KEY — no-op.
"""
import logging
from urllib.parse import urlparse

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

PENDING_KEY = "indexnow:pending"


def is_enabled() -> bool:
    return bool(getattr(settings, "INDEXNOW_KEY", ""))


def _host() -> str:
    host = getattr(settings, "INDEXNOW_HOST", "")
    if host:
        return host
    return urlparse(settings.SITE_URL).netloc


def key_location() -> str:
    return f"{settings.SITE_URL}/{settings.INDEXNOW_KEY}.txt"


def absolute(url: str) -> str:
    if not url:
        return ""
    if url.startswith("http"):
        return url
    return f"{settings.SITE_URL}{url}"


def enqueue(urls) -> int:
    """Кладёт URL в очередь (дедуп). Возвращает число новых. Без сети."""
    if not is_enabled():
        return 0
    if isinstance(urls, str):
        urls = [urls]
    fresh, seen_in_batch = [], set()
    for url in urls:
        au = absolute(url)
        if au and au not in seen_in_batch:
            seen_in_batch.add(au)
            fresh.append(au)
    if not fresh:
        return 0

    pending = cache.get(PENDING_KEY) or []
    seen = set(pending)
    added = [url for url in fresh if url not in seen]
    if added:
        pending.extend(added)
        max_len = getattr(settings, "INDEXNOW_QUEUE_MAX", 0)
        if max_len and len(pending) > max_len:
            pending = pending[-max_len:]
        cache.set(PENDING_KEY, pending, timeout=settings.INDEXNOW_QUEUE_TTL)
    return len(added)


def pending_count() -> int:
    return len(cache.get(PENDING_KEY) or [])


def clear():
    cache.delete(PENDING_KEY)


def flush(limit: int | None = None) -> dict:
    """Отправляет батч на все IndexNow-эндпоинты.

    Очередь чистится только при первом успешном (2xx) ответе: Яндекс и Bing
    отвечают по-разному, и терять URL из-за одного отказавшего эндпоинта нельзя.
    """
    if not is_enabled():
        return {"skipped": "disabled"}

    pending = cache.get(PENDING_KEY) or []
    if not pending:
        return {"skipped": "empty"}

    batch_limit = int(getattr(settings, "INDEXNOW_BATCH_LIMIT", 10000))
    limit = min(limit or batch_limit, len(pending))
    batch = pending[:limit]
    payload = {
        "host": _host(),
        "key": settings.INDEXNOW_KEY,
        "keyLocation": key_location(),
        "urlList": batch,
    }

    results = {}
    delivered = False
    for endpoint in settings.INDEXNOW_ENDPOINTS:
        try:
            resp = requests.post(
                endpoint,
                json=payload,
                timeout=20,
                headers={"Content-Type": "application/json; charset=utf-8"},
            )
            results[endpoint] = resp.status_code
            if 200 <= resp.status_code < 300:
                delivered = True
        except requests.RequestException as exc:
            results[endpoint] = f"error: {exc}"
            logger.warning("IndexNow: сбой отправки на %s: %s", endpoint, exc)

    if delivered:
        rest = pending[len(batch):]
        if rest:
            cache.set(PENDING_KEY, rest, timeout=settings.INDEXNOW_QUEUE_TTL)
        else:
            cache.delete(PENDING_KEY)

    return {"sent": len(batch), "delivered": delivered, "pending": pending_count(), "results": results}
