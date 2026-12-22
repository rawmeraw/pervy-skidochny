# Admitad для discountfirst.ru — что подключено и почему купоны не публикуются

Дата: 2026-12-22. Проверено на живом аккаунте вебмастера Admitad.

## Площадка

| | |
|---|---|
| Название | Первый Скидочный |
| ID площадки (website_id) | **3040843** |
| adspace | `ba52bda4-4c54-4c25-a414-01eabe5f87fc` |
| Адрес | https://discountfirst.ru |
| Статус | «На проверке» (верификация через мета-тег `mitgo-verification`, опубликован в `frontend/src/app/layout.tsx`) |

Площадка заведена веб-мастером `id.admitad.ru/create-adspace` (API-метода создания
площадки у нашего приложения нет — scopes только `coupons/referrals/banners`).
Мастер открывается только реальным кликом; программный `.click()` игнорируется.

## Подключение офферов

Каталог: `https://catalog.store.admitad.ru/ru/catalog/api/v1/website/{id}/offers/all/?limit=100&offset=N`
(1169 рекламодателей; `webmaster_available_connection.can_connect` — можно ли
подавать заявку; `moderation_info.moderation_type` — `auto` = мгновенно,
`manual` = заявка на рассмотрение рекламодателя).

Подписка: `POST https://catalog.store.admitad.ru/ru/catalog/api/v1/website/{id}/offers/{campaign_id}/connect/`
→ `200` успех, `409` уже подключено/нельзя, `429` частота (пауза ~8 с).

Итог волны 2026-12-22: 248 заявок по всем `auto`-кампаниям — 245 × 200, 3 × 409
(Letyshops PL, psychodemia.ru, Square Many GEOs). `manual` (901 кампания) не
трогали: mass-заявки с неверифицированной площадки — прямой путь к блокировке
возможности подавать заявки.

## Почему купоны Admitad не выходят на витрину

`GET https://api.admitad.com/coupons/` (scope `coupons`) отдаёт 1183 записи по
166 кампаниям, но набор полей фиксирован и **в нём нет ни `code`, ни ссылки**:

```
status, rating, campaign, description, short_name, exclusive, date_end, date_start,
id, regions, discount, types, image, species, categories, name, language,
is_unique, is_personal, is_tracking_promo_code, customer_type, has_affiliate_link, merchant
```

Замеры по всему фиду: `is_tracking_promo_code=True` — 0, `is_unique=True` — 0,
`is_personal=True` — 0, текстового поля кода нет у всех 1183 (из них
`species=promocode` — 645). Параметр `website_id` на выдачу не влияет
(1181/1183/1183/1183 для default/permlive/gdecourse/discountfirst) — фид
аккаунт-широкий, а не площадочный. Кабинетный
`/offers/{campaign}/coupons/` отвечает `200 []` и для кампаний с 38 купонами.

Вывод: трек-ссылку (и, вероятно, сами коды) даёт только генерация deeplink,
то есть scope **`links`**, который нашему приложению не выдан. Пока его нет,
карточки Admitad не публикуются по правилу витрины «нет ссылки = нет карточки»
(`active=tracked` в `promos/services.py`); в БД они лежат выключенными
(`source="admitad", is_active=False`, 119 шт. от старых прогонов).

## Что делать, когда верификация пройдёт

1. Выдать приложению scope `links` (кабинет → API и приложения) и проверить
   генерацию deeplink для 1–2 кампаний; тогда `import_admitad` начнёт
   публиковать карточки с корректной ссылкой.
2. Волна `manual`-заявок по купонным категориям (ритейл/бьюти/аптеки/еда/дом) —
   частями, с паузами, после появления первых подтверждённых заказов.
3. После этого прогнать `manage.py import_admitad` и сверить витрину.
