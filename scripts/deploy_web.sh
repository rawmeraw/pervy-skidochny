#!/usr/bin/env bash
# Деплой витрины Первый Скидочный (discountfirst.ru) на сервер gdecourse.
# Сборка всегда локальная (на сервере 1.9 ГБ RAM — next build его убьёт),
# на сервер летят исходники + готовый .next.
set -euo pipefail
HOST="${HOST:-gdecourse}"
SRC="$(cd "$(dirname "$0")/.." && pwd)/frontend"

cd "$SRC"
# NEXT_PUBLIC_* вшивается в бандл на сборке, а .env.local (он же для dev-порта
# 8766) имеет приоритет над .env.production — поэтому прод-адрес задаём
# явно в окружении команды, иначе кнопки на проде ведут на 127.0.0.1.
API_URL="${API_URL:-https://discountfirst.ru}" \
NEXT_PUBLIC_API_URL="${NEXT_PUBLIC_API_URL:-https://discountfirst.ru}" \
NEXT_PUBLIC_SITE_URL="${NEXT_PUBLIC_SITE_URL:-https://discountfirst.ru}" \
  npm run build
# .env.local — локальная конфигурация (порт dev-бэкенда), на сервере свой файл:
# не переносим и не удаляем его.
rsync -az --delete --exclude=node_modules --exclude=.next --exclude=.env.local --exclude=.env.production "$SRC/" "$HOST:/opt/skidki/web/"
rsync -az --delete "$SRC/.next/" "$HOST:/opt/skidki/web/.next/"
ssh "$HOST" 'systemctl restart skidki-web'
# Контроль на выходе: NEXT_PUBLIC_API_URL инлайнится в бандл, поэтому битый
# адрес виден только в готовом HTML. Локальный dev-адрес в href = кнопки не работают.
sleep 4
if ssh "$HOST" 'curl -s -m 15 http://127.0.0.1:3001/' | grep -q "127.0.0.1:8766"; then
  echo "!! в проде кнопки ведут на 127.0.0.1:8766 — соберите фронт с NEXT_PUBLIC_API_URL=https://discountfirst.ru" >&2
  exit 1
fi
echo "deployed: $(date)"
