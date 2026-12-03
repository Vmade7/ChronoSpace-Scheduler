#!/bin/sh
set -e

echo "[entrypoint] waiting for database..."
python manage.py wait_for_db

if [ "${USE_MINIO:-0}" = "1" ]; then
  echo "[entrypoint] initializing MinIO..."
  python manage.py init_minio
fi

echo "[entrypoint] applying migrations..."
python manage.py migrate --noinput

echo "[entrypoint] seeding base data and admin..."
python manage.py seed
python manage.py ensure_admin

if [ "${SEED_DEMO:-0}" = "1" ]; then
  echo "[entrypoint] seeding demo data..."
  python manage.py seed_demo
fi

echo "[entrypoint] collecting static files..."
python manage.py collectstatic --noinput

exec "$@"
