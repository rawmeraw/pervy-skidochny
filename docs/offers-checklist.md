# Чек-лист офферов для discountfirst.ru (обе партнёрки)

Дата: 2026-12-22. Живые списки — из API Advcake (`/offers`, `/promocodes`) и
Admitad (`/coupons`). Полные каталоги партнёрок API не отдают — блок «подключить»
составлен по рыночным данным, доступность проверяется в кабинете.

## A. Уже подключено в Advcake (59 офферов) — переподключить на новый ресурс

Цифра = активные промокоды сейчас.

### Доставка еды / продукты
- sushi-master.ru (6) · justfood.pro (3) · dostavka.magnit.ru (1) · tanukifamily.ru ·
  lavka.yandex.ru · food.vkusvill.ru · priem.menu · flor2u.ru · kotofoto.ru

### Образование (ядро текущей базы)
- netology.ru (7) · contented.ru (2) · pentaschool.ru (2) · skillbox.ru (2) ·
  skillfactory.ru (2) · talentsy.ru (2) · ege-hub.ru (1) · english.synergy.ru (1) ·
  fashionfactoryschool.com (1) · gb.ru (1) · hexlet.io (1) · karpov.courses (1) ·
  kids.skillbox.ru (1) · maed.ru (1) · mip.institute (1) · productstar.ru (1) ·
  school-xyz.com (1) · sf.education (1) · digitalskillsacademy.ru · edprodpo.com ·
  eng.skillbox.ru · hwschool.online · logomachine.ru · moscow.mba · mosdigitals.ru ·
  practicum.yandex.ru · psychodemia.ru · ucheba.ru · veronamodelsschool.ru

### Туризм
- tutu.ru (4) · kiwitaxi.ru (1) · ostrovok.ru (1) · level.travel

### Услуги / подписки
- afisha.yandex.ru (4) · docdoc.ru (1) · lk.sberhealth.ru (1) · ivi.ru ·
  plus.yandex.ru (Плюс / Кинопоиск / Музыка|Книги — 3 оффера) · delimobil.ru ·
  ticketland.ru

### Ритейл / финансы
- beeline.ru (2) · litres.ru (2) · printio.ru (1) · rigla.ru · samson-pharma.ru ·
  superapteka.ru · tbank.ru (мобайл) · tbank.ru (отели)

## B. Уже даёт купоны в Admitad (20 кампаний) — там же и запросить scope links

Яндекс Практикум (38) · Eduson.academy (22) · Foxford (14) · Яндекс Практикум
Английский (7) · Karpov.courses (6) · afisha.yandex.ru (6) · Tvigle (3) ·
Skysmart (3) · Broadway-moscow (3) · Учёба.ру (3) · Productstar (2) ·
Афиша в Т-Банке (2) · Школа управления РБК (2) · Афиша.ру (2) · Skyeng ·
Точка знаний · Синергия Английский · Yudaev.school · YES Education Group ·
mosdigitals

## C. Подключить в Advcake в первую очередь (много купонов/ниша пустая)

Продукты и доставка: Купер (Перекрёсток), Самокат, Пятёрочка/Ближние, Доставка.ру,
InFlavo, Додо Пицца, Ростик'с, Sushi-City, Yao Restaurant
Fashion: Sportmaster, Gloria Jeans, Befree, Love Republic, 12storeez, Melonage,
Rendez-Vous, Baon, Ecco, Lamoda (если появится в каталоге)
Красота/фарма: Золотое Яблоко, Рив Гош, Л'Этуаль, Улыбка Радуги, Apotheca,
eApteka/Apteka.ru-партнёры
Электроника/дом: М.Видео, Эльдорадо, Ситилинк, Технопарк, ВсеИнструменты.ру, OBI,
Максидом, Детский мир, Sima-Land
Подписки/кино: Okko, more.tv, Wink, Start, Иви-плюс, SберПрайм
Финансы/телеком: Альфа-Банк, Газпромбанк, ВТБ, МТС, МегаФон (по доступности —
финансовые часто с инвайт-модерацией)
Туризм: Travelata, Onlinetours, 101Hotels, BiletOмник? (S7), Аэроэкспресс

## D. Подключить в Admitad в первую очередь

Те же категории: Купер, Самокат, Lamoda, Золотое Яблоко, Рив Гош, Sportmaster,
Детский мир, М.Видео, Okko, more.tv, Wink, Travelata, Onlinetours, Skyeng (есть),
Фокфорд (есть), Tetika, Умскул, MAXIMUM, Skysmart (есть), Geeks, XYZ School (есть),
СберПрайм, МТС, Альфа-Банк, Т-Банк (есть), Совкомбанк, Деливери/Купер.ру

## E. Вне партнёрок (свои партнёрские программы — дают больше всего кодов)

- Ozon (partner program), Wildberries (WB Partners), МегаМаркет (advertizer),
  Яндекс Маркет (в составе Плюс-партнёрки), AliExpress (если вернётся),
  Avito?, Кион, Иви (своя афилейт-программа), apteka.ru, eApteka
Подключение прямых программ = отдельная регистрация, но там купоны публикуются
без ограничений deeplink'ов.

## Действия при подключении нового ресурса (discountfirst.ru)

1. Advcake: создать новый «сайт/площадку» в кабинете, подать заявку на все
   офферы списка A (массовая подписка), C — по доступности.
2. Admitad: добавить сайт, запросить у менеджера scope `links` (иначе /coupons/
   остаётся без кодов и deeplink'ов, как сейчас).
3. После модерации — переключить ключи/токены в `backend/.env` нового стенда и
   гонять `import_advcake` / `import_admitad` по cron раз в день.
