import re
import unicodedata
from django.db import models
from django.utils.text import slugify as django_slugify


def slugify(text: str) -> str:
    slug = django_slugify(unicodedata.normalize("NFKD", text or ""))
    slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-")
    return slug or "promo"


# Правила «халявных» бакетов по названию магазина — шире категорий сетей.
# Порядок важен: узкие направления стоят до широкой корзины магазинов.
BUCKET_RULES = [
    ("Супермаркеты", r"dixy|дикси|lavka|лавка|magnit|магнит|globus|глобус|lenta|лента|vkusvill|вкусвилл|perekrest|пят[её]рочк|metro|купер|sbermarket|spar|okey|окей|x5paket"),
    ("Доставка еды", r"justfood|priem|tanuki|тануки|sushi|суши|foodband|growfood|dominopizza|dostavka|доставк|prostoeda|pizz"),
    ("Техника и электроника", r"citilink|ситилинк|mvideo|м\.?видео|\bdns\b|technopark|ми-?shop|mi-shop|tefal|sberdevices|restore|re-store|gamepark|digis"),
    ("Дом и мебель", r"askona|аскона|divanboss|mnogomebeli|maxidom|littleone|dormeo|hoff|bigam|orteka|vseinstrumenti|petrovich|stroysd|kovry|matras"),
    ("Одежда и обувь", r"incanto|kanzler|markformelle|sela|snowqueen|снежная|zarina|галина|groupprice|gloria|befree|lamoda|econic|lancal|2moda|famivali|bast\.ru"),
    ("Красота и здоровье", r"rivegauche|гош|goldapple|золотое яблоко|rigla|ригла|superapteka|samson|zdravcity|gorzdrav|366\.ru|ozerki|budzdorov|apteka|pharm|randewoo|loccitane|babor|doctorslon|happylook|fitomarket|genotek|docdoc|alter\.ru|beauty|kosmet"),
    ("Авто и шины", r"blacktyres|koleso|autoteka|kolesa-darom|shina|tyres|tyre|wheelme|carprice|avto\.ru|driver\b"),
    ("Маркетплейсы и магазины", r"ozon|wildberries|aliexpress|megamarket|cdek\.shopping|shoppinglive|amwine|winelab|winestyle|printio|flor2u|finntrail|alpinabook|mann-ivanov-ferber|litnet|igroray|chitai|magaziz|pulyot|lazut"),
    ("Подписки и сервисы", r"yandex|яндекс|ivi|okko|start\.ru|kinopoisk|wink|premier|viju|yasno|litres|amediateka|360\.|citydrive|delimobil|plus\.|tvoe\.live|more\.tv|tvigle|kion|amEDIATEKA|postum|bookmate"),
    ("Путешествия", r"tutu|островок|ostrovok|travelata|kiwitaxi|aviasales|авиасейлс|leveltravel|level\.travel|uairlines|uralairlines|s7|pobeda|railway|bilet"),
    ("Финансы", r"tbank|tinkoff|alfa|vtb|ozon.*fin|finance\.ozon|sovcom|mtsbank|uralsib|otpbank|psbank|gazprombank|sber|сбер|renesans|inbank|acquirer"),
    ("Образование", r"skillbox|netology|hexlet|gb\.ru|geekbrains|skyeng|skysmart|foxford|practicum|eduson|contented|skillfactory|synergy|синерг|top-academy|coddy|ege-hub|onlineschool|tochka-school|точка знаний|anecole|ncpo|sf\.education|school|уч[её]б|школ|управлен|yudaev|yes education|rbk|институт|академ|kursy|проф|karpov|productstar|mosdigitals|maximark|education|universit"),
    ("Билеты и развлечения", r"afisha|афиша|kassir|ticketland|broadway|igosha|koncert|concert|event|театр|kino|кино|tvigle"),
    ("Услуги", r"kontur|reg\.ru|nic\.ru|mycomcon|pecom|cdek\.ru|profi\.ru|komus|miin|domofond|etagi|bankrot|strahov|ostin"),
]

# Категория сети у Advcake/Admitad слишком coarse: «Интернет-магазин» и «Услуги»
# — это не направление, а мусорная корзина. Маппим её в свои бакеты, иначе в
# чипах поиска появляются дубли («Туризм» рядом с «Путешествиями»).
CATEGORY_BUCKETS = {
    "Интернет-магазин": "Маркетплейсы и магазины",
    "Туризм": "Путешествия",
    "Услуги": "Услуги",
    "Образование": "Образование",
    "Финансы": "Финансы",
    "Красота и здоровье": "Красота и здоровье",
    "Доставка еды": "Доставка еды",
}


def bucket_for(name: str, fallback: str = "") -> str:
    low = (name or "").lower()
    for label, pat in BUCKET_RULES:
        if re.search(pat, low):
            return label
    return CATEGORY_BUCKETS.get(fallback or "") or fallback or "Прочее"


# Города присутствия по известным офферам (перенесено из permlive import_offers).
CITIES_BY_OFFER_ID = {
    1010: ["Пермь", "Москва", "СПб", "Екатеринбург", "Челябинск", "Новосибирск", "Томск", "Барнаул", "Краснодар", "Ярославль", "Тула", "Воронеж", "Рязань", "Липецк", "Пенза", "Ростов-на-Дону", "Сочи", "Астрахань", "Волгоград", "Саратов", "Тольятти", "Оренбург", "Уфа", "Самара", "Казань", "Нижний Новгород"],
    995: ["Пермь", "Москва", "СПб", "Екатеринбург", "Казань", "Нижний Новгород", "Самара", "Ростов-на-Дону", "Краснодар", "Воронеж", "Тула", "Тверь", "Ярославль", "Уфа", "Владимир", "Саратов", "Иваново", "Липецк", "Рязань"],
    835: ["Пермь", "Москва", "Екатеринбург", "Воронеж", "Самара", "Краснодар", "Курск"],
    721: ["Москва"], 987: ["Москва"], 989: ["Москва"],
    598: ["Москва", "СПб"], 1029: ["Москва", "СПб"], 11: ["Москва", "СПб"],
}


def _norm(text: str) -> str:
    """Текст для поиска: нижний регистр и один пробел между словами.

    Нужен потому, что SQLite сворачивает регистр в LIKE только для ASCII:
    `icontains` по кириллице там регистрозависим («Суши» ≠ «суши»), и
    ?q=суши не находил «Суши Мастер». Держим нормализованную копию полей.
    """
    return " ".join(str(text or "").lower().split())


class Store(models.Model):
    name = models.CharField("Магазин (домен из сети)", max_length=200)
    # Витринное имя бренда: и Advcake, и Admitad отдают name=домен
    # («food.vkusvill.ru»), а «ВкусВилл» существует только в тексте описания.
    # Заполняет команда set_titles по выверенному списку; пусто = показываем домен.
    title = models.CharField("Название для витрины", max_length=120, blank=True, default="")
    slug = models.SlugField("Слаг", max_length=220, unique=True)
    category = models.CharField("Категория сети", max_length=120, blank=True, default="")
    cat_alias = models.CharField("Алиас категории", max_length=80, blank=True, default="")
    bucket = models.CharField("Направление", max_length=80, blank=True, default="", db_index=True)
    cities = models.JSONField("Города", default=list, blank=True)
    website = models.URLField("Сайт", blank=True, default="")
    # В Advcake/Admitad поле name = домен, а русское название бренда живёт только
    # в описании оффера. Держим его, чтобы поиск «Ситилинк» находил citilink.ru.
    description = models.TextField("Описание", blank=True, default="")
    source = models.CharField("Источник", max_length=20, default="advcake", db_index=True)
    external_id = models.CharField("ID в сети", max_length=80, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    # Нормализованный поисковый текст (см. _norm): имя, домен, описание, категория.
    search_text = models.CharField("Поисковый индекс", max_length=1200, blank=True, default="", editable=False)

    class Meta:
        verbose_name = "Магазин"
        verbose_name_plural = "Магазины"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["source", "external_id"], condition=~models.Q(external_id=""), name="uniq_store_source_ext"),
        ]

    def __str__(self):
        return self.name

    @property
    def display(self) -> str:
        """Как показывать бренд в витрине: русское имя, а домен — уточнением."""
        return self.title or self.name

    def refresh_search_text(self) -> None:
        self.search_text = _norm(" ".join([self.title, self.name, self.description, self.category]))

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
        self.refresh_search_text()
        fields = kwargs.get("update_fields")
        if fields is not None:
            kwargs["update_fields"] = set(fields) | {"search_text"}
        super().save(*args, **kwargs)


class Promo(models.Model):
    class Source(models.TextChoices):
        ADVCAKE = "advcake", "Advcake"
        ADMITAD = "admitad", "Admitad"
        MANUAL = "manual", "Вручную"

    class Audience(models.TextChoices):
        UNKNOWN = "", "Не определён"
        NEW = "new", "Только для новых"
        ALL = "all", "Для всех"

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
    # Определяется из текста оффера при импорте: часть сетей не даёт структурированного
    # поля, поэтому пустое значение = «не знаем», в UI не показываем ничего.
    audience = models.CharField("Аудитория", max_length=8, choices=Audience.choices, blank=True, default="", db_index=True)
    # Многоразовость сети в фидах не отдают; ставим True только при явном
    # тексте акции («многоразовый», «при каждом заказе», «повторные заказы»).
    reusable = models.BooleanField("Многоразовый код", default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    # Нормализованный поисковый текст по акции и магазину (см. _norm).
    search_text = models.CharField("Поисковый индекс", max_length=2000, blank=True, default="", editable=False)

    class Meta:
        verbose_name = "Промокод"
        verbose_name_plural = "Промокоды"
        ordering = ["store__name", "title"]
        constraints = [
            models.UniqueConstraint(fields=["source", "external_id"], condition=~models.Q(external_id=""), name="uniq_promo_source_ext"),
        ]

    def refresh_search_text(self) -> None:
        """Собрать поисковый индекс акции (магазин ищется по своему индексу)."""
        self.search_text = _norm(" ".join([self.title, self.code, self.discount_label]))

    def save(self, *args, **kwargs):
        self.refresh_search_text()
        fields = kwargs.get("update_fields")
        if fields is not None:
            kwargs["update_fields"] = set(fields) | {"search_text"}
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.store} — {self.title[:60]}"

    @property
    def has_code(self) -> bool:
        return bool(self.code.strip())
