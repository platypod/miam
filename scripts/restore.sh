#!/bin/sh
# Puts back a folder made by backup.sh, here or on a new machine with its own .env:
#   scripts/restore.sh backups/miam-20260101-030000
# The dump goes into a new database, which then takes the place of the current one. If anything
# fails before that, nothing has changed. The current one is kept as "miam_before".
set -eu
folder=$(cd "${1:?which backup folder?}" && pwd)
[ -f "$folder/database.dump" ] && [ -f "$folder/data.tar" ] || { echo "Not a backup folder: $folder" >&2; exit 1; }
cd "$(dirname "$0")/.."
sql() { docker compose exec -T db psql -U miam -v ON_ERROR_STOP=1 -q "$@"; }

docker compose up -d --wait db
sql -d postgres -c "DROP DATABASE IF EXISTS miam_restored"
sql -d postgres -c "CREATE DATABASE miam_restored TEMPLATE template0"
docker compose exec -T db pg_restore -U miam -d miam_restored --no-owner --exit-on-error --single-transaction <"$folder/database.dump"
# Old sessions would sign in again a phone that was signed out since.
sql -d miam_restored -c "DELETE FROM session"

docker compose stop app
# Photos never change once written: extracting over the current ones cannot damage them.
docker compose run --rm --no-deps -T app python -c "
import sys, tarfile
with tarfile.open(fileobj=sys.stdin.buffer, mode='r|') as tar:
    tar.extractall('/data', filter='data')" <"$folder/data.tar"
sql -d postgres -c "DROP DATABASE IF EXISTS miam_before"
sql -d postgres -c "ALTER DATABASE miam RENAME TO miam_before" -c "ALTER DATABASE miam_restored RENAME TO miam"
docker compose up -d --wait app
echo "Restored. Everyone signs in again. Once you have checked, drop the previous database:"
echo "  docker compose exec db dropdb -U miam miam_before"
