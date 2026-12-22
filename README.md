# Первый Скидочный — агрегатор промокодов (MVP, локально)

Промокоды и скидки магазинов/сервисов: поиск, направления, города, копирование
кода, переход по партнёрской ссылке. Стек как у gdecourse: Django 5 + DRF
(SQLite локально) + Next.js 16 (App Router, RSC) + TypeScript.

Дизайн: акцент `#FF4D1C` на кремовой «бумаге купонов» `#FFF7EC`, Unbounded
(заголовки/цифры) + Onest (UI) + JetBrains Mono (промокоды).

## Запуск локально

```bash
# backend (Django, порт 8766)
cd backend
set -a && . ./.env && set +a
python manage.py migrate
python manage.py import_advcake   # живые купоны+офферы Advcake (CAKE_API_KEY)
python manage.py import_admitad   # купоны Admitad (помечаются неактивными без deeplink)
python manage.py runserver 127.0.0.1:8766

# frontend (Next.js, порт 3210)
cd frontend
npm install   # или symlink/clone node_modules из gdecourse
cp .env.example .env.local  # API_URL + NEXT_PUBLIC_API_URL = http://127.0.0.1:8766
npm run build && npm run start -- -p 3210
# http://127.0.0.1:3210/
```

Ключи — только в `backend/.env` (в git не попадает): `CAKE_API_KEY`,
`ADMITAD_CLIENT_ID/SECRET`. После подключения новых офферов в кабинетах
Advcake/Admitad импорт перевызывается — витрина обновится сама.

## Структура

- `backend/promos` — Store/Promo, публичный API `/api/v1/` (+ `/meta/`),
  `/go/<id>/` 302-редирект со счётчиком кликов; админка для ручной курации.
- `backend/promos/services.py` — импорт Advcake (`/promocodes` + `/offers`)
  и Admitad (`/coupons`, scope `coupons`). Admitad-купон публикуется только с
  трекинговой ссылкой/кодом: сейчас API их не отдаёт (scope `links` не выдан),
  поэтому Admitad-записи лежат неактивными до получения доступа.
- `frontend/src` — главная с «Халявой дня» (featured из `/meta/`),
  `/store/<slug>/`, `/promo/<id>/`, прокси подсчёта копирований `/api/copy/<id>`.

## Ограничения прода (когда будет домен/сервер)

Второе Next-приложение на сервере gdecourse (2 ГБ) не поместится надёжно —
нужен апгрейд до 4 ГБ или отдельный VPS. Локально ограничений нет.
