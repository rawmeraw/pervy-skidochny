#!/usr/bin/env bash
# Деплой бэкенда «Первого Скидочного» (discountfirst.ru) на сервер gdecourse.
# Переносим только код: БД, .env и venv на сервере свои (секретов в git нет).
# После копирования — миграции, сборка статики, рестарт юнита.
set -euo pipefail
HOST="${HOST:-gdecourse}"
SRC="$(cd "$(dirname "$0")/.." && pwd)/backend"

rsync -az --delete \
  --exclude=__pycache__ --exclude=db.sqlite3 --exclude=.env --exclude=.venv \
  --exclude=staticfiles --exclude=media --exclude=cache "$SRC/" "$HOST:/opt/skidki/backend/"

ssh "$HOST" 'cd /opt/skidki/backend && set -a && . ./.env && set +a && /opt/skidki/venv/bin/python manage.py migrate --noinput && /opt/skidki/venv/bin/python manage.py collectstatic --noinput >/dev/null && systemctl restart skidki-backend && sleep 2 && systemctl is-active skidki-backend'
echo "backend deployed: $(date)"
