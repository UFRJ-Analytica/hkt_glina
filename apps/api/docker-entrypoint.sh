#!/bin/sh
set -eu

if [ -n "${DATABASE_URL:-}" ]; then
  uv run --locked --no-dev alembic upgrade head
fi

exec uv run --locked --no-dev uvicorn app.main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --proxy-headers \
  --forwarded-allow-ips="*"
