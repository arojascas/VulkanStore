#!/bin/sh
set -e

flask --app app db upgrade

if [ "$SEED_DEMO" = "true" ]; then
  flask --app app seed
fi

exec gunicorn --bind 0.0.0.0:8000 --workers "$GUNICORN_WORKERS" --access-logfile - "app:create_app()"
