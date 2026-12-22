import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-pervy-skidochny")
DEBUG = os.environ.get("DEBUG", "1") == "1"
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "promos",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]

ROOT_URLCONF = "config.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [], "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {"default": {
    "ENGINE": "django.db.backends.sqlite3",
    "NAME": BASE_DIR / "db.sqlite3",
}}

LANGUAGE_CODE = "ru-ru"
TIME_ZONE = "Europe/Moscow"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# File-based cache: очередь IndexNow пишут и gunicorn, и management-команды
# импорта — locmem у них был бы у каждого процесса свой и терялся.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.filebased.FileBasedCache",
        "LOCATION": str(BASE_DIR / "cache"),
    }
}
os.makedirs(BASE_DIR / "cache", exist_ok=True)

# Продакшн (DEBUG=0): cookie только по HTTPS + CSRF для боевого домена.
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    CSRF_TRUSTED_ORIGINS = [
        "https://discountfirst.ru", "https://www.discountfirst.ru",
        "http://127.0.0.1:8766", "http://127.0.0.1:8767",
    ]

CAKE_API_KEY = os.environ.get("CAKE_API_KEY", "")
ADMITAD_CLIENT_ID = os.environ.get("ADMITAD_CLIENT_ID", "")
ADMITAD_CLIENT_SECRET = os.environ.get("ADMITAD_CLIENT_SECRET", "")
# Экспорт купонов из кабинета веб-мастера (личный URL с токеном). Нужен потому, что
# REST /coupons/ отдаёт метаданные без кода и без трекинг-ссылки, а scope `links`
# (генерация deeplink) приложению не выдан: админка показывает только «Список купонов».
ADMITAD_EXPORT_URL = os.environ.get("ADMITAD_EXPORT_URL", "")

# Абсолютный адрес витрины: нужен sitemap.xml, robots.txt и ping сетей.
SITE_URL = os.environ.get("SITE_URL", "https://discountfirst.ru").rstrip("/")

# IndexNow (Яндекс + Bing): мгновенный пинг об изменении страниц. Ключ должен
# лежать в frontend/public/<INDEXNOW_KEY>.txt — иначе сети не подтвердят домен.
INDEXNOW_KEY = os.environ.get("INDEXNOW_KEY", "")
INDEXNOW_HOST = os.environ.get("INDEXNOW_HOST", "")
INDEXNOW_ENDPOINTS = (
    "https://yandex.com/indexnow",
    "https://www.bing.com/indexnow",
    "https://api.indexnow.org/indexnow",
)
INDEXNOW_BATCH_LIMIT = int(os.environ.get("INDEXNOW_BATCH_LIMIT", "10000"))
INDEXNOW_QUEUE_TTL = int(os.environ.get("INDEXNOW_QUEUE_TTL", str(60 * 60 * 24 * 7)))
INDEXNOW_QUEUE_MAX = int(os.environ.get("INDEXNOW_QUEUE_MAX", "5000"))
