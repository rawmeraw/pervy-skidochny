"""Импорт источников в Store/Promo. Механика — как в gdecourse/permlive:
Advcake /promocodes + /offers (ключ pass=), Admitad /coupons (scope=coupons).
"""
import logging
import re
from datetime import date

import requests
from django.conf import settings

from .models import CITIES_BY_OFFER_ID, Promo, Store, bucket_for, slugify

logger = logging.getLogger(__name__)


def _parse_date(value: str):
    try:
        return date.fromisoformat((value or "")[:10]) if value else None
    except ValueError:
        return None


def _disc(p: dict):
    d, t = p.get("discount"), p.get("discount_type") or ""
    if d and "percent" in t:
        return f"−{int(d)}%", int(d), "percent"
    if d and t == "cashback":
        # Кешбэк — не скидка в чеке, плюс и слово в подписи обязательны.
        return f"+{int(d)}% кешбэк", int(d), t
    if d and "rub" in t:
        return f"−{int(d):,} ₽".replace(",", " "), int(d), "rub"
    return (p.get("short_name") or "Скидка").strip(), 0, t


_CODE_PLACEHOLDER = re.compile(r"^(?:adv ?cake|adcake|adv|test\d*|demo|промокод|код|coupon|x+|-+|null|undefined)$", re.I)


def _clean_code(code: str) -> str:
    """Advcake отдаёт в поле кода заглушку «advcake» — не выдуманный, но нерабочий
    набор символов. Копировать его как промокод нельзя: показываем карточку
    без кода (кнопка «Забрать скидку» остаётся)."""
    clean = " ".join((code or "").split()).strip()
    return "" if _CODE_PLACEHOLDER.match(clean) else clean


# Конкретная выгода в названии лендинга: цифра или явное обещание. Нужна, чтобы
# не публиковать карточку «Скидка» без единой детали — Advcake кладёт в
# landings[] и страницы сервиса («Онлайн-кинотеатр ivi», «Техническая ссылка»),
# и сами акции («Скидка 15% на заказ», «35 дней подписки»).
_LAND_BENEFIT = re.compile(
    r"скидк|скидк[аи]|выгод|эконом|подарок|в подарок|подарочн|бесплатн|кешбэк|кэшбэк|балл|бонус"
    r"|промокод|акци|розыгрыш|без процентов|по цене|за\s*\d|\d+\s*%|\d+\s*(?:руб|₽)|\d+\s*(?:дней|месяц|урок|курс|покупк)"
    r"|до\s*\d|-\s*\d|всего за|спасибо|халва|пушкинск",
    re.I,
)
_PCT = re.compile(r"(\d{1,3})\s*%")
# Сумма скидки ищет только рядом со словом о выгоде: «подарок при заказе от
# 3000 рублей» — это порог, а не скидка.
_RUB = re.compile(r"(?:скидк\w*|выгод\w*|эконом\w*|минус|-)\s*(\d[\d\s]{2,9})\s*(?:руб|₽)", re.I)


def _deal(text: str):
    """(число, тип) выгоды из текста акции; 0 — если чисел нет."""
    low = text.lower()
    m = _PCT.search(text)
    if m:
        n = int(m.group(1))
        if 0 < n <= 100:
            kind = "cashback" if ("кешбэк" in low or "кэшбэк" in low) else "percent"
            return n, kind
    m = _RUB.search(text)
    if m:
        n = int(re.sub(r"\D", "", m.group(1)))
        if n >= 50:
            return n, "rub"
    return 0, ""


def _offer_landing(o: dict):
    """Лендинг оффера с самой ощутимой выгодой: promotional=true отделяет
    акцию от страницы сервиса, среди акций берём ту, где больше скидка."""
    best = None
    for l in o.get("landings") or []:
        name = " ".join(str(l.get("name") or "").split())
        link = (l.get("link") or "").strip()
        if not link or not name or not _LAND_BENEFIT.search(name):
            continue
        if str(l.get("promotional")).lower() not in ("true", "1"):
            continue
        value, kind = _deal(name)
        rank = (value, -int(str(l.get("id") or "0").lstrip("ln") or 0))
        if best is None or rank > best[0]:
            best = (rank, l, name, value, kind)
    return best[1:] if best else None


def _offer_label(name: str, value: int, kind: str) -> str:
    if kind == "percent":
        return f"−{value}%"
    if kind == "cashback":
        return f"+{value}% кешбэк"
    if kind == "rub":
        return f"−{value:,} ₽".replace(",", " ")
    return "Акция"


_ZW = re.compile(r"[\u200b\u200c\u200d\ufeff]")


def _clean_text(text: str) -> str:
    """Мусор из карточек Advcake: нулевые ширины перед «Скидка 5%», хвост
    «(о)», незакрытая кавычка. В UI это выглядит как опечатка витрины."""
    t = " ".join(_ZW.sub("", str(text or "")).split()).strip()
    t = re.sub(r"\s*\([а-яa-z]\)$", "", t)
    t = t.rstrip(" .—-,;:")
    if t.count("«") > t.count("»"):
        t = t[:t.rfind("«")].rstrip(" .—-,;:")
    return t


def _offer_title(name: str) -> str:
    clean = _clean_text(name)
    if clean and clean[0].islower():
        clean = clean[0].upper() + clean[1:]
    return clean[:400]


# Аудитория купона. Структурированного поля нет ни в Advcake, ни (часто) в Admitad,
# поэтому признак вытащили бы только из текста. Пустой результат = «не знаем» —
# в UI ничего не показываем, выдумывать нельзя.
_AUD_NEW = re.compile(
    r"нов(?:ый|ых|ым|ую|ые|а|ой)\s+(?:клиент|пользовател|покупател|абонент|заказ|регистрац|обращен)"
    r"|для\s+нов(?:ых|ым|ие|х)?\b|только\s+нов|перв(?:ый|ое|ую|ого|ом)\s+(?:заказ|покупк|регистрац|вход|списание)"
    r"|\bnew(?![a-zа-я])|\bfirst\s+order\b",
    re.I,
)
_AUD_ALL = re.compile(
    r"(?:для|на)\s+(?:всех|все[хм]?\s+(?:клиент|пользовател|покупател))|любой\s+(?:клиент|покупател)"
    r"|повторн\w*\s+(?:заказ|покупк)|постоянн\w*\s+(?:клиент|покупател)|втор(?:ой|ое|ые|ому)\s+заказ",
    re.I,
)

# «Многоразовый» = один и тот же код применяют не один раз. Ни в Advcake, ни в
# Admitad такого поля нет (в фиде Admitad is_unique/is_personal всегда False —
# замер по всем 1183 записям), поэтому признак берём только из явных
# формулировок самой акции. Противоречия проверяем первыми: leomax пишет
# «Промокод действует один раз для одного клиента» рядом с «действует на первые
# и повторные заказы», gorzdrav — «Действует на 3 покупки» только для новых
# пользователей. Не уверен — не показываем.
_REUSE = re.compile(
    r"многораз\w*|неоднократн\w*|несколько раз|не однораз\w*"
    r"|при каждо\w*\s+\S*(?:заказ|покупк)\w*"
    r"|повторн\w*\s+(?:заказ|покупк|применени|использован)"
    r"|втор\w*\s+заказ"
    r"|(?:количество|число)\s+применени\w*|применени\w*[^.]{0,30}не огранич",
    re.I,
)
_ONCE = re.compile(r"однораз\w*|действует один раз|только один раз|один раз для одного|\bразов", re.I)


def _promo_text(p: dict, code: str = "", title: str = "") -> str:
    promo = p.get("promotion") or {}
    return " ".join(str(x or "") for x in (
        title, code, p.get("name"), p.get("short_name"), p.get("description"),
        promo.get("title"), promo.get("description"),
    ))


def _audience(p: dict, code: str = "", title: str = "") -> str:
    # Admitad отдаёт штатное поле customer_type — ему верим больше текста.
    ct = str(p.get("customer_type") or "").lower()
    if ct in ("new", "only_new", "onlynew"):
        return "new"
    if ct in ("all", "existing"):
        return "all"
    text = _promo_text(p, code, title)
    if _AUD_NEW.search(text):
        return "new"
    if _AUD_ALL.search(text):
        return "all"
    return ""


def _reusable(p: dict, code: str = "", title: str = "") -> bool:
    text = _promo_text(p, code, title)
    if _ONCE.search(text) or _AUD_NEW.search(text):
        return False
    return bool(_REUSE.search(text))


def _store(source, external_id, name, category="", cat_alias="", website="", description=""):
    ext = str(external_id or "")
    store, _ = Store.objects.get_or_create(
        source=source, external_id=ext,
        defaults={"name": name, "bucket": bucket_for(name, category)},
    )
    changed = False
    for field, value in [("name", name), ("category", category), ("cat_alias", cat_alias),
                         ("website", website), ("description", (description or "")[:600])]:
        if value and getattr(store, field) != value:
            setattr(store, field, value); changed = True
    if not store.bucket:
        store.bucket = bucket_for(name, category); changed = True
    if ext.isdigit() and int(ext) in CITIES_BY_OFFER_ID and (not store.cities):
        store.cities = CITIES_BY_OFFER_ID[int(ext)]; changed = True
    if changed:
        store.save()
    return store


def _promo(source, external_id, store, title, code, p, url, active=True):
    label, value, dtype = _disc(p)
    code = _clean_code(code)
    _, created = Promo.objects.update_or_create(
        source=source, external_id=str(external_id or ""),
        defaults={
            "store": store, "title": (_clean_text(title) or label)[:400], "code": code,
            "discount_label": label, "discount_value": value, "discount_type": dtype,
            "date_start": _parse_date(p.get("date_start") or ""), "date_end": _parse_date(p.get("date_end") or ""),
            "url": (url or "")[:1500], "is_active": active,
            "used_7d": p.get("used_7d") if isinstance(p.get("used_7d"), int) else None,
            "audience": _audience(p, code, title),
            "reusable": _reusable(p, code, title),
        },
    )
    return created


def _fetch_advcake(path, key, extra=None):
    """Обход страницы API. `total` в ответе Advcake равен размеру страницы, а не
    общему числу записей, поэтому ориентироваться можно только на пустую/короткую
    страницу; limit сервер всё одно режет до 100."""
    out, offset, page = [], 0, 100
    while True:
        params = {"pass": key, "limit": page, "offset": offset, **(extra or {})}
        resp = requests.get(f"https://api.advcake.com/{path}", params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        if not data.get("success"):
            raise RuntimeError(str(data)[:300])
        batch = data.get("data") or []
        out.extend(batch); offset += len(batch)
        if len(batch) < page:
            return out
        if offset > 5000:  # страховка от зацикливания на кривом offset
            logger.warning("Advcake /%s: остановлен обход на %s записях", path, offset)
            return out


def import_advcake() -> dict:
    key = settings.CAKE_API_KEY
    if not key:
        raise RuntimeError("CAKE_API_KEY не задан")
    today = date.today()
    offers = _fetch_advcake("offers", key, {"with_landings": 1})
    promos = _fetch_advcake("promocodes", key)
    by_id = {}
    for o in offers:
        cat = o.get("category") or {}
        by_id[o["id"]] = _store("advcake", o["id"], o.get("name") or str(o["id"]),
                                cat.get("name") or "", cat.get("alias") or "", o.get("website_url") or "",
                                o.get("description") or "")
    created = updated = skipped = 0
    seen_offer_ids = set()
    for p in promos:
        if not p.get("active"):
            skipped += 1; continue
        end = _parse_date(p.get("date_end") or "")
        if end and end < today:
            skipped += 1; continue
        store = by_id.get(p.get("offer_id"))
        if store is None:
            store = _store("advcake", p.get("offer_id"), p.get("offer_name") or "?", website=p.get("offer_url") or "")
            by_id[p.get("offer_id")] = store
        if _promo("advcake", p.get("id"), store, p.get("short_name") or p.get("description"),
                  p.get("name") or "", p, p.get("referral_link") or p.get("offer_url") or ""):
            created += 1
        else:
            updated += 1
        seen_offer_ids.add(p.get("offer_id"))
    # Офферы без купонов — карточками «акция по ссылке», но только те, у кого в
    # landings[] есть реальная акция (promotional=true + выгода в названии).
    # Первая версия брала первое предложение описания бренда, и карточка
    # выглядела так: «Скидка» + «РИВ ГОШ является одной из крупнейших сетей» —
    # непонятно, что дают, пока не перейдёшь. Такие не публикуем (22.12.2026 —
    # 34 оффера из 67).
    created_offers = set()
    for o in offers:
        if o["id"] in seen_offer_ids:
            continue
        picked = _offer_landing(o)
        if picked is None:
            continue
        land, name, value, kind = picked
        url = (land.get("link") or "").strip()
        if not url:
            continue
        p_like = {"discount": value or None, "discount_type": kind,
                  "short_name": _offer_label(name, value, kind)}
        if _promo("advcake", f"offer-{o['id']}", by_id[o["id"]], _offer_title(name), "", p_like, url):
            created += 1
        else:
            updated += 1
        created_offers.add(o["id"])
    # Протухшие/отключённые в API — выключаем локально.
    live_ext = {str(p["id"]) for p in promos if p.get("active") and not ((_parse_date(p.get("date_end") or "") or today) < today)}
    live_ext |= {f"offer-{i}" for i in created_offers}
    Promo.objects.filter(source="advcake", is_active=True).exclude(external_id__in=live_ext).update(is_active=False)
    return {"offers": len(offers), "promocodes": len(promos), "created": created, "updated": updated,
            "skipped": skipped, "offer_cards": len(created_offers)}


def _admitad_token() -> str:
    resp = requests.post("https://api.admitad.com/token/", data={
        "client_id": settings.ADMITAD_CLIENT_ID, "client_secret": settings.ADMITAD_CLIENT_SECRET,
        "grant_type": "client_credentials", "scope": "coupons",
    }, timeout=25)
    resp.raise_for_status()
    return resp.json()["access_token"]


def import_admitad() -> dict:
    if not (settings.ADMITAD_CLIENT_ID and settings.ADMITAD_CLIENT_SECRET):
        raise RuntimeError("ADMITAD_CLIENT_ID/SECRET не заданы")
    token = _admitad_token()
    today = date.today()
    created = updated = skipped = 0
    offset = 0
    while True:
        resp = requests.get("https://api.admitad.com/coupons/", params={"limit": 100, "offset": offset},
                            headers={"Authorization": f"Bearer {token}"}, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        batch = data.get("results") or []
        for c in batch:
            if (c.get("status") or "") != "active":
                skipped += 1; continue
            end = _parse_date(c.get("date_end") or "")
            if end and end < today:
                skipped += 1; continue
            camp = c.get("campaign") or {}
            store = _store("admitad", camp.get("id"), camp.get("name") or "?",
                           website=camp.get("site_url") or "")
            code = ""
            for f in ("code", "promocode", "promo_code"):
                if c.get(f):
                    code = str(c[f]); break
            disc = c.get("discount")
            p_like = {"discount": "".join(ch for ch in str(disc or "") if ch.isdigit()) or None,
                      "customer_type": c.get("customer_type"),
                      "discount_type": "percent" if disc and "%" in str(disc) else "",
                      "short_name": c.get("short_name"),
                      # Текст акции нужен для признаков аудитории/многоразовости:
                      # штатного поля для них в фидах нет.
                      "description": c.get("description") or c.get("name") or ""}
            url = c.get("link") or c.get("url") or camp.get("site_url") or ""
            # /coupons/ не отдаёт ни код, ни трекинговую ссылку — её даёт
            # только генерация deeplink (scope links приложению не выдан).
            # Без неё карточка не публикуется: вести «партнёрскую» кнопку
            # просто на сайт магазина нельзя.
            tracked = bool(code or c.get("link") or c.get("url"))
            if _promo("admitad", c.get("id"), store, c.get("short_name") or c.get("description") or c.get("name"),
                      code, p_like, url, active=tracked):
                created += 1
            else:
                updated += 1
        offset += len(batch)
        if not batch or offset >= (data.get("_meta") or {}).get("count", 0):
            break
    return {"created": created, "updated": updated, "skipped": skipped}
