#!/bin/bash
set -euo pipefail

# Ensure sqlite DB and storage directories exist
STORAGE_DIR="${MEDIA_ROOT:-storage}"
SCREENSHOTS_DIR="${SCREENSHOTS_DIR:-$STORAGE_DIR/screenshots}"
STATIC_ROOT_DIR="${STATIC_ROOT:-staticfiles}"
SQLITE_DB="${DJANGO_DB_PATH:-db.sqlite3}"

mkdir -p "$STORAGE_DIR" \
	"$(dirname "$SCREENSHOTS_DIR")" \
	"$STATIC_ROOT_DIR"

mkdir -p "$SCREENSHOTS_DIR"
mkdir -p "${BROWSER_PROFILE_DIR:-$STORAGE_DIR/profiles}"
mkdir -p "${BROWSER_COOKIES_DIR:-$STORAGE_DIR/cookies}"
touch "$SQLITE_DB"

python manage.py migrate --noinput

if [[ "${SKIP_COLLECTSTATIC:-0}" != "1" ]]; then
	python manage.py collectstatic --noinput
fi

exec "$@"
