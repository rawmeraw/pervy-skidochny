"""Публичное API «Первого Скидочного» + /go-редирект со счётчиком кликов."""
from datetime import date

from django.conf import settings
from django.db.models import Count, F, Q
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Promo, Store
from .search import expand_query


def promo_dict(p: Promo) -> dict:
    return {
        "id": p.id,
        "kind": "promo" if p.has_code else "offer",
        "store": p.store.display,
        "store_slug": p.store.slug,
        "store_domain": p.store.name if p.store.title else "",
        "store_website": p.store.website,
        "title": p.title,
        "code": p.code,
        "discount": p.discount_label,
        "discount_value": p.discount_value,
        "discount_type": p.discount_type,
        "date_end": p.date_end.isoformat() if p.date_end else "",
        "url": p.url,
        "go_url": f"/go/{p.id}/",
        "category": p.store.category or p.store.bucket,
        "cat_alias": p.store.cat_alias,
        "bucket": p.store.bucket,
        "cities": p.store.cities or ["Вся Россия"],
        "source": p.source,
        "audience": p.audience,
        "reusable": p.reusable,
        # Сеть отдаёт name=домен, русское название бренда — только в описании.
        # Нужно, чтобы поиск «Ситилинк» находил citilink.ru.
        "hint": (p.store.description or "")[:90],
        "used_7d": p.used_7d,
        "clicks": p.clicks,
        "copies": p.copies,
        # Нужно для lastmod в sitemap: без него карта сайта врёт о свежести страниц.
        "updated_at": p.updated_at.strftime("%Y-%m-%d"),
    }


def _city_store_ids(city: str) -> list[int]:
    """ID магазинов, где акция действует в `city`.

    Lookup'ы по JSONField (contains/icontains) ведут себя по-разному на SQLite и
    PostgreSQL и молча отдают 0 строк, а магазинов сотни — считаем в Python.
    Федеральная акция («Вся Россия» или пустой список гео) действует в любом
    городе, поэтому город = городские + федеральные.
    """
    federal = "Вся Россия"
    ids = []
    for pk, cities in Store.objects.values_list("id", "cities"):
        cs = cities or [federal]
        if city in cs or (city != federal and federal in cs):
            ids.append(pk)
    return ids


@api_view(["GET"])
def promo_list(request):
    qs = Promo.objects.select_related("store").filter(is_active=True)
    today = date.today()
    qs = qs.filter(Q(date_end__isnull=True) | Q(date_end__gte=today))
    q = (request.query_params.get("q") or "").strip()
    if q:
        # Транслит + синонимы: «такси» находит Kiwi Taxi, «sushi» — Суши Мастер.
        # Ищем по нормализованным индексам (нижний регистр): на SQLite кириллица
        # в LIKE регистрозависима, и icontains по исходным полям ловил «суши»
        # только при точном совпадении регистра.
        cond = Q()
        for term in expand_query(q):
            low = term.lower()
            cond |= (Q(search_text__contains=low) | Q(store__search_text__contains=low))
        qs = qs.filter(cond)
    bucket = request.query_params.get("bucket") or ""
    if bucket:
        qs = qs.filter(store__bucket=bucket)
    city = (request.query_params.get("city") or "").strip()
    if city:
        qs = qs.filter(store_id__in=_city_store_ids(city))
    if request.query_params.get("has_code") == "1":
        qs = qs.exclude(code="").exclude(code__isnull=True)
    if request.query_params.get("reusable") == "1":
        qs = qs.filter(reusable=True)
    audience = request.query_params.get("audience") or ""
    if audience in ("new", "all"):
        qs = qs.filter(audience=audience)
    ordering = request.query_params.get("ordering") or "popular"
    if ordering == "expiring":
        qs = qs.order_by(F("date_end").asc(nulls_last=True), "-discount_value")
    elif ordering == "discount":
        qs = qs.order_by("-discount_value", "-used_7d")
    else:
        # «Популярное» = реальные действия пользователей на витрине: копирования
        # за 7 дней (из сети), затем всего копирований и переходов. Пока трафика
        # мало и все счётчики нулевые, порядок определяет полезность карточки:
        # с промокодом выше (code.desc — пустой код в конце), дальше по размеру
        # скидки и по сроку. Без этого хвоста сортировка по нулям отдавала
        # случайный порядок БД, и «наверху» оказывалось что попало.
        qs = qs.order_by(
            F("used_7d").desc(nulls_last=True),
            "-copies", "-clicks",
            F("code").desc(nulls_last=True),
            "-discount_value",
            F("date_end").asc(nulls_last=True),
            "id",
        )
    # Витрина грузит список целиком и фильтрует на клиенте, поэтому сервер
    # отдаёт всё активное. Кап — страховка от неограниченного роста фидов
    # (каждая карточка ~0.8 КБ gzip), count при этом всегда настоящий.
    total = qs.count()
    items = [promo_dict(p) for p in qs[:2000]]
    return Response({"count": total, "returned": len(items), "items": items})


@api_view(["GET"])
def promo_detail(request, pk: int):
    p = get_object_or_404(Promo.objects.select_related("store"), pk=pk, is_active=True)
    return Response(promo_dict(p))


@api_view(["GET"])
def store_detail(request, slug: str):
    s = get_object_or_404(Store, slug=slug)
    today = date.today()
    promos = s.promos.filter(is_active=True).filter(Q(date_end__isnull=True) | Q(date_end__gte=today))
    return Response({
        "name": s.display, "domain": s.name if s.title else "", "slug": s.slug,
        "category": s.category, "bucket": s.bucket,
        "cities": s.cities or ["Вся Россия"], "website": s.website,
        "description": s.description,
        "items": [promo_dict(p) for p in promos],
    })


@api_view(["GET"])
def meta(request):
    today = date.today()
    base = Promo.objects.filter(is_active=True).filter(Q(date_end__isnull=True) | Q(date_end__gte=today))
    buckets = (Store.objects.filter(promos__in=base).values("bucket")
               .annotate(n=Count("promos", distinct=True)).order_by("bucket"))
    cities = set()
    for c in Store.objects.filter(promos__in=base).values_list("cities", flat=True):
        cities.update(c or [])
    featured_qs = (base.exclude(code="").select_related("store")
                   .order_by("-discount_value", "date_end").first())
    return Response({
        "count": base.count(),
        "with_code": base.exclude(code="").count(),
        "for_all": base.filter(audience="all").count(),
        "reusable": base.filter(reusable=True).count(),
        "stores": Store.objects.filter(promos__in=base).distinct().count(),
        "buckets": [{"name": b["bucket"] or "Прочее", "count": b["n"]} for b in buckets],
        "cities": sorted(cities, key=lambda c: (0 if c == "Вся Россия" else 1, c)),
        "featured": promo_dict(featured_qs) if featured_qs else None,
        "generated": today.isoformat(),
    })


@api_view(["POST"])
def copy_promo(request, pk: int):
    p = get_object_or_404(Promo, pk=pk, is_active=True)
    Promo.objects.filter(pk=p.pk).update(copies=F("copies") + 1)
    return Response({"ok": True, "code": p.code})


def go_redirect(request, pk: int):
    """Клик по партнёрской ссылке: счётчик + 302 на URL рекламодателя."""
    p = get_object_or_404(Promo, pk=pk)
    Promo.objects.filter(pk=p.pk).update(clicks=F("clicks") + 1)
    target = p.url or p.store.website or "/"
    return HttpResponseRedirect(target)


def verification_key(request, key: str):
    """/{INDEXNOW_KEY}.txt — файл верификации IndexNow."""
    if key and key == getattr(settings, "INDEXNOW_KEY", ""):
        return HttpResponse(key, content_type="text/plain; charset=utf-8")
    raise Http404
