#!/bin/sh
set -eu

python scripts/init_db.py --database-url "$DATABASE_URL"
exec gunicorn \
    --bind 0.0.0.0:8000 \
    --workers 2 \
    --threads 4 \
    --timeout 360 \
    backend.wsgi:app
