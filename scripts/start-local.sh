#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"

export DATABASE_URL="${DATABASE_URL:-sqlite:///$BACKEND/yoga_local.db}"
export CORS_ORIGINS="${CORS_ORIGINS:-http://localhost:3000}"
export NEXT_PUBLIC_API_URL="${NEXT_PUBLIC_API_URL:-http://localhost:8000}"

echo "==> Backend: $DATABASE_URL"

cd "$BACKEND"
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
.venv/bin/pip install -q -r requirements.txt

.venv/bin/python -m app.db.seed
.venv/bin/python -m app.crawler.runner --city moscow
.venv/bin/python -m app.crawler.runner --city spb

echo "==> Starting API on http://localhost:8000"
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 &
API_PID=$!

cd "$FRONTEND"
if [ ! -d node_modules ]; then
  npm install
fi

echo "==> Starting frontend on http://localhost:3000"
NEXT_PUBLIC_API_URL="$NEXT_PUBLIC_API_URL" npm run dev &
WEB_PID=$!

echo ""
echo "Готово:"
echo "  Сайт:  http://localhost:3000"
echo "  API:   http://localhost:8000/docs"
echo ""
echo "Остановка: kill $API_PID $WEB_PID"

wait
