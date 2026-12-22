"""Импорт источников в Store/Promo. Advcake — REST API (/promocodes, /offers);
Admitad — личный экспорт-фид купонов (у API-приложения нет scope links, см. ниже).
"""
import csv
import io
import logging
import re
from datetime import date
from urllib.parse import quote, urlparse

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


_CODE_PLACEHOLDER = re.compile(
    r"^(?:adv ?cake|adcake|admitad|adv|test\d*|demo|промокод|код|coupon|null|undefined|"
    r"not ?required|не ?требуется|без ?кода|нет|no|n/?a|x+|-+)$",
    re.I,
)
# Admitad пишет в поле кода «admi_fri_*»: звёздочка — это шаблон, а не символ
# промокода. Скопированный «admi_fri_*» в корзине не работает, поэтому такие
# коды не показываем: карточка остаётся со ссылкой и подписью акции.
_CODE_WILDCARD = re.compile(r"[*?{}]")


def _clean_code(code: str) -> str:
    """Advcake отдаёт в поле кода заглушку «advcake», Admitad — «Not required».
    Копировать их как промокод нельзя: показываем карточку без кода (кнопка
    «Забрать скидку» остаётся)."""
    clean = " ".join((code or "").split()).strip()
    if _CODE_WILDCARD.search(clean):
        return ""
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


# Суммы, которые называет сама карточка: «−20 000 руб. на программы с ВУЗами».
_STATED_RUB = re.compile(r"(\d[\d\s]{0,9})\s*(?:руб|₽)", re.I)
_STATED_PCT = re.compile(r"(\d{1,3})\s*%")


def _clamp_disc(value: int, dtype: str, text: str) -> int:
    """Сеть ставит в discount максимум по всем акциям оффера, а карточка описывает
    одну из них: у Нетологии бейдж был −30 000 ₽ при тексте «−20 000 руб. на
    программы с ВУЗами», и «Халява дня» на витрине обещала больше, чем давала.
    Число из текста карточки сильнее — бейдж не может его превышать."""
    if not value or not text:
        return value
    if dtype == "rub":
        nums = [int(m.group(1).replace(" ", "")) for m in _STATED_RUB.finditer(text)]
    elif dtype in ("percent", "cashback"):
        nums = [int(m.group(1)) for m in _STATED_PCT.finditer(text) if 0 < int(m.group(1)) <= 100]
    else:
        return value
    return min(value, max(nums)) if nums else value


def _promo(source, external_id, store, title, code, p, url, active=True):
    code = _clean_code(code)
    label, value, dtype = _disc(p)
    stated = _clamp_disc(value, dtype, _promo_text(p, code, title))
    if stated != value:
        label, value, dtype = _disc({**p, "discount": str(stated), "discount_type": dtype})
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


# --- Экспорт купонов Admitad (CSV из кабинета веб-мастера) ---

# REST /coupons/ отдаёт метаданные без кода и без трекинг-ссылки, а scope `links`
# (генерация deeplink) приложению не выдан — в кабинете у приложения только
# «Список купонов». Зато у веб-мастера есть личный экспорт-фид, где есть и код
# (promocode), и трекинг-ссылка (gotolink). Его и импортируем: ADMITAD_EXPORT_URL.
CYRILLIC = re.compile(r"[а-яё]", re.I)
RU_DOMAIN = re.compile(r"\.(?:ru|рф|su)(?:/|$)", re.I)
# «AliExpress WW», «ITab RU», «Harfington Many GEOs», «OnePlus [CPS] ID» —
# гео-хвосты к бренду не относятся и на витрине выглядят мусором.
_GEO_NOISE = re.compile(
    r"[\s_\[(]+(?:ww|ru|by|kz|ua|pl|hu|cz|de|fr|es|it|id|in|ae|sa|eu|us|uk|nl|global|"
    r"worldwide|many\s+geos?|cps|ww\s*cps)\b[\)\]]*\s*$",
    re.I,
)


def _brand_name(name: str) -> str:
    """«AliExpress WW» → «AliExpress», «Интернет-магазин «билайн»» — как есть."""
    n = " ".join((name or "").split()).strip()
    while True:
        stripped = _GEO_NOISE.sub("", n).strip()
        if not stripped or stripped == n:
            return n or (name or "").strip()
        n = stripped


def _feed_domain(url: str) -> str:
    net = (urlparse(url or "").netloc or "").lower()
    return net[4:] if net.startswith("www.") else net


# «Международные» TLD: бренд живёт на алиexpress.com, а покупателю из России
# открывается aliexpress.ru — это один магазин, а не два.
_GLOBAL_TLDS = {"com", "net", "org", "info", "eu", "pro", "online", "press", "shop",
                "store", "biz", "academy", "diet", "io", "me", "dev", "app"}
# Страновые домены кампаний: Rulez.by, sz.kz, doctorslon.kz, travelking.pl. Промокод
# из них не сработать у покупателя из РФ, а «скидка на Kazakhstan» на витрине — обман.
_COUNTRY_TLDS = {"kz", "by", "ua", "pl", "tr", "hu", "cz", "sk", "de", "at", "ch", "fr", "es",
                 "it", "pt", "nl", "be", "se", "no", "dk", "fi", "gr", "ro", "bg", "rs", "ae",
                 "sa", "qa", "il", "za", "br", "mx", "ar", "cl", "us", "ca", "in", "id", "my",
                 "sg", "th", "vn", "jp", "kr", "hk", "tw", "au", "nz", "mx"}


def _domain_parts(url: str) -> tuple[str, str]:
    """«tyumen.sushi-master.ru» → («sushi-master», «ru»)."""
    labels = _feed_domain(url).split(".")
    if len(labels) < 2:
        return labels[0] if labels and labels[0] else "", ""
    return labels[-2], labels[-1]


def _store_by_domain(url: str):
    """Один бренд может быть и в Advcake, и в Admitad (AliExpress, Суши Мастер,
    Билайн, Eduson, mi-shop): карточки должны лежать на одной странице магазина,
    иначе витрина покажет два одинаковых бренда с разными названиями.

    Ищем по корню домена, а не по всей строке: у Admitad сайт кампании
    «aliexpress.com», а сеть Advcake даёт «aliexpress.ru»; у «Суши Мастер» в фиде
    региональный поддомен tyumen.sushi-master.ru.
    """
    label, tld = _domain_parts(url)
    if not label:
        return None
    hit = Store.objects.filter(website__icontains=f"{label}.{tld}").first() if tld else None
    if hit:
        return hit
    # Разные TLD одного бренда: спортивно-техническая зона (.com у бренда, .ru у
    # витрины) — объединяем, страновые домены отсекает фильтр кампаний выше.
    if tld in _GLOBAL_TLDS:
        return Store.objects.filter(website__icontains=f"{label}.").first()
    return None


def _feed_disc(value: str):
    """«10%» → (10, percent), «1 000 ₽» → (1000, rub), пусто → (0, '')."""
    v = " ".join(str(value or "").split())
    n = int(re.sub(r"\D", "", v) or 0)
    if "%" in v:
        return n, "percent"
    if "₽" in v or "руб" in v.lower():
        return n, "rub"
    return n, ""


def _is_ru_campaign(rows: list[dict]) -> bool:
    """Витрина про русские скидки, а фид отдаёт всё: «ES Brand day: get €2…»,
    Sunsky с кодами на чешские цвета чехлов, Travelking PL. Кампанию берём, если
    в ней есть кириллица, ₽ в скидке или домен .ru — и не берём, если сайт
    кампании живёт на страновом домене другой страны."""
    label, tld = _domain_parts(rows[0].get("site") or "")
    if tld in _COUNTRY_TLDS:
        return False
    for r in rows:
        if (CYRILLIC.search(f"{r.get('name') or ''} {r.get('description') or ''}")
                or "₽" in (r.get("discount") or "")
                or RU_DOMAIN.search(r.get("site") or "")):
            return True
    return False


def _collapse_coupons(rows: list[dict]) -> list[dict]:
    """Один код на десятки товарных позиций — одна акция, а не двадцать карточек
    (Sunsky: 66 чехлов iPhone с одним кодом EDA0104527). С кодом схлопываем по
    коду, без кода — по названию акции; из группы берём русскоязычную строку."""
    groups: dict[str, dict] = {}
    for r in rows:
        code = _clean_code(r.get("promocode") or "")
        key = code.lower() or " ".join((r.get("name") or "").lower().split())
        cur = groups.get(key)
        prefer = 1 if CYRILLIC.search(r.get("name") or "") else 0
        if cur is None or prefer > (1 if CYRILLIC.search(cur.get("name") or "") else 0):
            groups[key] = r
    return list(groups.values())


# Категории Admitad приходят по-английски («Personal Care & Pharmacy») — без
# маппинга они протекают в чипы витрины рядом с русскими направлениями.
ADMITAD_CATEGORIES = {
    "food": "Доставка еды",
    "computers & electronics": "Техника и электроника",
    "personal care & pharmacy": "Красота и здоровье",
    "toys, kids & babies": "Маркетплейсы и магазины",
    "gifts & flowers": "Маркетплейсы и магазины",
    "clothing": "Одежда и обувь",
    "watches & jewelry": "Маркетплейсы и магазины",
    "sports & recreation": "Маркетплейсы и магазины",
    "services": "Услуги",
    "diy, garden": "Дом и мебель",
    "homeware": "Дом и мебель",
    "tours & travels": "Путешествия",
    "hobby & stationery": "Маркетплейсы и магазины",
}


def _feed_label(r: dict, value: int) -> str:
    """Подпись выгоды, когда числа в фиде нет. Поле types у Admitad ненадёжно:
    Adminvps помечает «Gift for an order» обычный переезд хостинга. Поэтому
    «Подарок» ставим только когда о подарке сказано в самом названии."""
    if value:
        return ""
    types = (r.get("types") or "").lower()
    name = (r.get("name") or "").lower()
    if "free delivery" in types and "order discount" not in types:
        return "Бесплатная доставка"
    if "подарок" in name or "в подарок" in name:
        return "Подарок"
    if "бесплатн" in name:
        return "Бесплатно"
    return "Акция"


def _coupon_rank(r: dict):
    """Кто попадёт в лимит на кампанию: сначала с кодом, потом с большей скидкой,
    потом то, что скоро закончится (акция «горит» полезнее вечной)."""
    code = _clean_code(r.get("promocode") or "")
    value, _ = _feed_disc(r.get("discount"))
    end = _parse_date(r.get("date_end") or "")
    days_left = (end - date.today()).days if end else 9999
    return (bool(code), value, -days_left)


def _admitad_bucket(categories: str) -> str:
    """«Services, New Year 2027» → первый узнаваемый бакет, иначе «Прочее»."""
    for part in (categories or "").split(","):
        mapped = ADMITAD_CATEGORIES.get(part.strip().lower())
        if mapped:
            return mapped
    return "Прочее"


def _is_ru_row(r: dict) -> bool:
    """Внутри одной кампании лежат купоны чужих гео: «ES Brand day: get €2…»,
    «%70`e varan indirimler» (Turkish), «UK New User codes: £7-£4», служебные
    строки Advcake-типа «Home page (Smart links)». Витрина про русские скидки,
    поэтому публикуем только строку с русским текстом и без чужой валюты."""
    text = f"{r.get('name') or ''} {r.get('description') or ''}"
    if not CYRILLIC.search(text):
        return False
    if re.search(r"[$€£¥₩]", text):
        return False
    return not re.search(
        r"\b(?:uah|huf|czk|pln|ron|kzt|gbp|eur|usd|mdl|rsd|sek|nok|jpy|krw|idr|thb|inr|try)\b"
        r"|\b(?:uk|us|usa|ca|au|es|pt|it|de|fr|pl|cz|nl|be|ua|hu|ro|kz|by|ae|in|id|sa|tr|jp|kr|il|vn|my|sg|worldwide|europe)\b",
        text, re.I,
    )


def _coupon_rank(r: dict):
    """Кто попадёт в лимит на кампанию: сначала с кодом, потом с большей скидкой,
    потом то, что скоро закончится (акция «горит» полезнее вечной)."""
    code = _clean_code(r.get("promocode") or "")
    value, _ = _feed_disc(r.get("discount"))
    end = _parse_date(r.get("date_end") or "")
    days_left = (end - date.today()).days if end else 9999
    return (bool(code), value, -days_left)


def _admitad_active_ids(export_url: str) -> set[str] | None:
    """ID кампаний, которые реально подключены к площадке (connection_status=active).

    Экспорт-фид обычно успевает почиститься, когда рекламодатель отключает
    веб-мастера, но не гарантировано: «Square Many GEOs» прислала письмо о
    прекращении сотрудничества (нарушение правил PopUp/ClickUnder), и крутить её
    купоны после такого — риск для аккаунта. Статус берём из API (scope
    advcampaigns_for_website выдан), id площадки парсим из самого URL фида, чтобы
    они не могли разойтись. None — проверка недоступна (нет кредитов или сеть не
    ответила): импорт не роняем, но и молча публикуем только то, что в фиде.
    """
    if not (settings.ADMITAD_CLIENT_ID and settings.ADMITAD_CLIENT_SECRET):
        return None
    m = re.search(r"/websites/(\d+)/", export_url or "")
    if not m:
        logger.warning("Admitad: не удалось определить id площадки из ADMITAD_EXPORT_URL")
        return None
    try:
        token = requests.post("https://api.admitad.com/token/", data={
            "client_id": settings.ADMITAD_CLIENT_ID, "client_secret": settings.ADMITAD_CLIENT_SECRET,
            "grant_type": "client_credentials", "scope": "advcampaigns_for_website",
        }, timeout=25).json()["access_token"]
        active, offset = set(), 0
        while True:
            resp = requests.get(f"https://api.admitad.com/advcampaigns/website/{m.group(1)}/",
                                params={"limit": 100, "offset": offset},
                                headers={"Authorization": f"Bearer {token}"}, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            batch = data.get("results") or []
            for c in batch:
                if c.get("connection_status") == "active":
                    active.add(str(c.get("id")))
            offset += len(batch)
            if not batch or offset >= (data.get("_meta") or {}).get("count", 0):
                break
        return active
    except (requests.RequestException, KeyError, ValueError) as exc:
        logger.warning("Admitad: статусы подключений недоступны (%s), полагаемся на фид", exc)
        return None


def import_admitad(per_campaign: int = 8) -> dict:
    """Импорт купонов Admitad из личного экспорт-фида (см. ADMITAD_EXPORT_URL)."""
    url = settings.ADMITAD_EXPORT_URL
    if not url:
        raise RuntimeError("ADMITAD_EXPORT_URL не задан (личный экспорт купонов из кабинета Admitad)")
    resp = requests.get(url, timeout=90)
    resp.raise_for_status()
    resp.encoding = "utf-8-sig"
    rows = list(csv.DictReader(io.StringIO(resp.text), delimiter=";"))
    today = date.today()
    active_ids = _admitad_active_ids(url)

    by_camp: dict[str, list[dict]] = {}
    for r in rows:
        cid = (r.get("advcampaign_id") or "").strip()
        if cid:
            by_camp.setdefault(cid, []).append(r)

    stores = {}
    created = updated = skipped = 0
    live_ids = set()
    seen_cards = set()
    seen_titles = set()
    not_connected = 0
    # Одну и ту же акцию рекламодатель раздаёт через обе сети (Билайн «Приз2026»
    # есть и в Advcake, и в Admitad): вторая карточка с тем же кодом — это дубль
    # на витрине, а не новый купон. Advcake импортируется раньше, уступаем ему.
    taken_codes = set()
    for p in Promo.objects.filter(is_active=True).exclude(source="admitad"):
        if p.code:
            taken_codes.add((p.store_id, p.code.lower()))
        seen_titles.add((p.store_id, " ".join(p.title.split()).lower()))
    for cid, camp_rows in by_camp.items():
        if active_ids is not None and cid not in active_ids:
            # Кампания отключена (declined) или ещё на модерации (pending): её
            # материалы на витрине быть не должны, даже если фид их не убрал.
            skipped += len(camp_rows)
            not_connected += 1
            continue
        if not _is_ru_campaign(camp_rows):
            skipped += len(camp_rows)
            continue
        rows_ru = [r for r in camp_rows if _is_ru_row(r)]
        skipped += len(camp_rows) - len(rows_ru)
        if not rows_ru:
            continue
        first = camp_rows[0]
        brand = _brand_name(first.get("advcampaign_name") or "")
        site = (first.get("site") or "").strip()
        domain = _feed_domain(site)
        store = _store_by_domain(site) or _store("admitad", cid, brand or domain or f"camp-{cid}",
                                                 category=_admitad_bucket(first.get("categories") or ""),
                                                 website=site)
        stores[cid] = store.display
        for r in sorted(_collapse_coupons(rows_ru), key=_coupon_rank, reverse=True):
            code = _clean_code(r.get("promocode") or "")
            link = (r.get("gotolink") or r.get("promolink") or "").strip()
            end = _parse_date(r.get("date_end") or "")
            if end and end < today:
                # Фид обновляется не мгновенно: вчерашняя акция не должна жить на витрине.
                skipped += 1
                continue
            types = (r.get("types") or "").lower()
            # У строк «только бесплатная доставка» скидки нет: Admitad кладёт в
            # discount мусор («99%»), который на витрине выглядел бы как «−99%».
            if "free delivery" in types and "order discount" not in types:
                value, kind = 0, ""
            else:
                value, kind = _feed_disc(r.get("discount"))
            text = f"{r.get('name') or ''} {r.get('description') or ''}"
            title = " ".join((r.get("name") or "").split())
            # «1%» Admitad ставит там, где скидки в процентах нет («Месяц пользования
            # в подарок»). Верим тексту акции: если своей цифры в нём нет — снимаем
            # число и подпись, иначе витрина врёт про размер скидки.
            if kind == "percent" and value <= 1:
                t_value, t_kind = _deal(text)
                value, kind = (t_value, t_kind) if t_value else (0, "")
            if not re.search(r"[А-Яа-яЁёA-Za-z]", title):
                # В name попадают и служебные строки («-05») — карточка с таким
                # заголовком выглядит сломанной.
                skipped += 1
                continue
            if not code and not value and not _LAND_BENEFIT.search(text):
                # Ни кода, ни числа — значит вся ценность в тексте. Если её там нет,
                # это не скидка, а анонс («Рем Дигга возвращается в Казань»,
                # «Программа лояльности для стилистов»): такую карточку не публикуем.
                skipped += 1
                continue
            key = (store.pk, code.lower(), value, kind, title.lower())
            if not link or key in seen_cards:
                skipped += 1
                continue
            if (code and (store.pk, code.lower()) in taken_codes) or (store.pk, title.lower()) in seen_titles:
                skipped += 1
                continue
            seen_cards.add(key)
            seen_titles.add((store.pk, title.lower()))
            if code:
                taken_codes.add((store.pk, code.lower()))
            p_like = {
                "discount": value or None, "discount_type": kind,
                # Подпись без числа: у Admitad вид акции («Free delivery»,
                # «Gift for an order») честнее, чем придуманная «Скидка».
                "short_name": _feed_label(r, value), "name": title,
                "description": r.get("description") or "",
                "date_start": r.get("date_start") or "", "date_end": r.get("date_end") or "",
                "customer_type": (r.get("customer_type") or "").strip().lower(),
            }
            if _promo("admitad", f"cp{r['id']}", store, r.get("name") or "", code, p_like, link):
                created += 1
            else:
                updated += 1
            live_ids.add(f"cp{r['id']}")
            if len([k for k in seen_cards if k[0] == store.pk]) >= per_campaign:
                break
    # Протухшие в фиде (или выпавшие за лимит/фильтр) — выключаем локально.
    Promo.objects.filter(source="admitad", is_active=True).exclude(external_id__in=live_ids).update(is_active=False)
    return {"rows": len(rows), "campaigns": len(by_camp), "not_connected": not_connected,
            "stores": len(stores), "created": created, "updated": updated, "skipped": skipped}


def notify_search_engines() -> dict:
    """Сообщает Яндексу и Google, что sitemap.xml изменился.

    Импорт меняет витрину ежедневно (протухшие коды снимаются), а сети обходят
    карту сайта сами раз в несколько дней. ping бесплатен, ничего не гарантирует,
    но ускоряет появление новых магазинов в индексе и исчезновение мусора.
    Ошибки только логируем: cron импорта не должен падать из-за чужого вебмастера.
    """
    sitemap = quote(f"{settings.SITE_URL}/sitemap.xml", safe="")
    targets = {
        "yandex": f"https://yandex.ru/webmaster/sitemap?sitemap={sitemap}",
        "google": f"https://www.google.com/webmasters/sitemaps/ping?sitemap={sitemap}",
    }
    out = {}
    for name, url in targets.items():
        try:
            out[name] = requests.get(url, timeout=15).status_code
        except requests.RequestException as exc:
            logger.warning("ping %s не удался: %s", name, exc)
            out[name] = None
    return out
