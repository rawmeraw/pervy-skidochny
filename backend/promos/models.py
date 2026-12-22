import re
import unicodedata
from django.db import models
from django.utils.text import slugify as django_slugify


def slugify(text: str) -> str:
    slug = django_slugify(unicodedata.normalize("NFKD", text or ""))
    slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-")
    return slug or "promo"


# Правила «халявных» бакетов по названию магазина — шире категорий сетей.
BUCKET_RULES = [
    ("Супермаркеты", r"dixy|дикси|lavka|лавка|magnit|магнит|globus|глобус|lenta|лента|vkusvill|вкусвилл|perekrest|пят[её]рочк|metro|купер|sbermarket|spar|okey|окей"),
    ("Доставка еды", r"justfood|priem|tanuki|тануки|sushi|суши|foodband|growfood|dominopizza|dostavka|доставк|prostoeda|pizz"),
    ("Маркетплейсы и магазины", r"ozon|wildberries|aliexpress|lamoda|megamarket|citilink|mvideo|vseinstrumenti|hoff|shop\.mts|beeline|dns|technopark|onliner|otello"),
    ("Подписки и сервисы", r"yandex|яндекс|ivi|okko|start|kinopoisk|wink|premier|viju|yasno|litres|amediateka|360\.|citydrive|delimobil|plus\."),
    ("Красота и здоровье", r"rivegauche|goldapple|золотое яблоко|rigla|ригла|superapteka|samson|zdravcity|gorzdrav|366\.ru|ozerki|budzdorov|apteka|pharm|randewoo|loccitane|babor"),
    ("Путешествия", r"tutu|ostrovok|travelata|kiwitaxi|aviasales|авиасейлс|leveltravel|uairlines|uralairlines"),
    ("Финансы", r"tbank|tinkoff|alfa|vtb|ozon.*fin|finance\.ozon|sovcom|mtsbank|uralsib|otpbank|psbank|gazprombank|sber|сбер"),
    ("Образование", r"skillbox|netology|hexlet|gb\.ru|geekbrains|skyeng|skysmart|foxford|practicum|eduson|contented|skillfactory|synergy|top-academy|coddy"),
]


def bucket_for(name: str, fallback: str = "") -> str:
    low = (name or "").lower()
    for label, pat in BUCKET_RULES:
        if re.search(pat, low):
            return label
    return fallback or "Прочее"


# Города присутствия по известным офферам (перенесено из permlive import_offers).
CITIES_BY_OFFER_ID = {
    1010: ["Пермь", "Москва", "СПб", "Екатеринбург", "Челябинск", "Новосибирск", "Томск", "Барнаул", "Краснодар", "Ярославль", "Тула", "Воронеж", "Рязань", "Липецк", "Пенза", "Ростов-на-Дону", "Сочи", "Астрахань", "Волгоград", "Саратов", "Тольятти", "Оренбург", "Уфа", "Самара", "Казань", "Нижний Новгород"],
    995: ["Пермь", "Москва", "СПб", "Екатеринбург", "Казань", "Нижний Новгород", "Самара", "Ростов-на-Дону", "Краснодар", "Воронеж", "Тула", "Тверь", "Ярославль", "Уфа", "Владимир", "Саратов", "Иваново", "Липецк", "Рязань"],
    835: ["Пермь", "Москва", "Екатеринбург", "Воронеж", "Самара", "Краснодар", "Курск"],
    721: ["Москва"], 987: ["Москва"], 989: ["Москва"],
    598: ["Москва", "СПб"], 1029: ["Москва", "СПб"], 11: ["Москва", "СПб"],
}


class Store(models.Model):
    name = models.CharField("Магазин", max_length=200)
    slug = models.SlugField("Слаг", max_length=220, unique=True)
    category = models.CharField("Категория сети", max_length=120, blank=True, default="")
    cat_alias = models.CharField("Алиас категории", max_length=80, blank=True, default="")
    bucket = models.CharField("Направление", max_length=80, blank=True, default="", db_index=True)
    cities = models.JSONField("Города", default=list, blank=True)
    website = models.URLField("Сайт", blank=True, default="")
    source = models.CharField("Источник", max_length=20, default="advcake", db_index=True)
    external_id = models.CharField("ID в сети", max_length=80, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Магазин"
        verbose_name_plural = "Магазины"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["source", "external_id"], condition=~models.Q(external_id=""), name="uniq_store_source_ext"),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # Слаг обязан быть уникален, а варианты одного бренда
        # («tbank.ru», «tbank.ru (Influence)») дают одинаковую базу.
        base = slugify(self.name.split("(")[0].strip())
        if not self.slug or self.slug == base:
            slug, n = base, 2
            qs = Store.objects.exclude(pk=self.pk)
            ext = (self.external_id or "").strip()
            if ext:
                slug = f"{base}-{ext}"[:220]
            while qs.filter(slug=slug).exists():
                slug = f"{base}-{n}"[:220]
                n += 1
            self.slug = slug
        if not self.bucket:
            self.bucket = bucket_for(self.name, self.category)
        if not self.cities:
            self.cities = CITIES_BY_OFFER_ID.get(int(self.external_id) if str(self.external_id).isdigit() else -1, ["Вся Россия"])
        super().save(*args, **kwargs)


class Promo(models.Model):
    class Source(models.TextChoices):
        ADVCAKE = "advcake", "Advcake"
        ADMITAD = "admitad", "Admitad"
        MANUAL = "manual", "Вручную"

    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name="promos", verbose_name="Магазин")
    title = models.CharField("Заголовок", max_length=400)
    code = models.CharField("Промокод (пусто — скидка по ссылке)", max_length=120, blank=True, default="")
    discount_label = models.CharField("Скидка текстом", max_length=120, blank=True, default="")
    discount_value = models.PositiveIntegerField("Скидка числом", default=0)
    discount_type = models.CharField("Тип скидки", max_length=20, blank=True, default="")
    date_start = models.DateField("Начало", null=True, blank=True)
    date_end = models.DateField("Окончание", null=True, blank=True)
    url = models.URLField("Партнёрская ссылка", max_length=1500, blank=True, default="")
    source = models.CharField("Источник", max_length=20, choices=Source.choices, default=Source.ADVCAKE, db_index=True)
    external_id = models.CharField("ID в сети", max_length=80, blank=True, default="")
    is_active = models.BooleanField("Активен", default=True, db_index=True)
    copies = models.PositiveIntegerField("Копирований", default=0)
    clicks = models.PositiveIntegerField("Переходов", default=0)
    used_7d = models.PositiveIntegerField("Использовано за 7д (API)", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Промокод"
        verbose_name_plural = "Промокоды"
        ordering = ["store__name", "title"]
        constraints = [
            models.UniqueConstraint(fields=["source", "external_id"], condition=~models.Q(external_id=""), name="uniq_promo_source_ext"),
        ]

    def __str__(self):
        return f"{self.store} — {self.title[:60]}"

    @property
    def has_code(self) -> bool:
        return bool(self.code.strip())
