#!/usr/bin/env bash
# Деплой витрины Первый Скидочный (discountfirst.ru) на сервер gdecourse.
# Сборка всегда локальная (на сервере 1.9 ГБ RAM — next build его убьёт),
# на сервер летят исходники + готовый .next.
set -euo pipefail
HOST="${HOST:-gdecourse}"
SRC="$(cd "$(dirname "$0")/.." && pwd)/frontend"

cd "$SRC"
npm run build
rsync -az --delete --exclude=node_modules --exclude=.next "$SRC/" "$HOST:/opt/skidki/web/"
rsync -az --delete "$SRC/.next/" "$HOST:/opt/skidki/web/.next/"
ssh "$HOST" 'systemctl restart skidki-web'
echo "deployed: $(date)"
