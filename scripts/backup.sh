#!/bin/sh
# Saves the database and the photos of a Docker Compose installation in a new folder:
#   scripts/backup.sh [where]      default: backups/
# The database goes first: a photo added in between is saved without being used, which is
# harmless. The other way round, a dish could lose its photo.
set -eu
umask 077 # it holds allergies, addresses and email addresses
where=$(mkdir -p "${1:-backups}" && cd "${1:-backups}" && pwd)
cd "$(dirname "$0")/.."
folder="$where/miam-$(date +%Y%m%d-%H%M%S)"
mkdir "$folder.partial"
docker compose exec -T db pg_dump -U miam -d miam --format=custom --no-owner >"$folder.partial/database.dump"
docker compose exec -T db pg_restore --list <"$folder.partial/database.dump" >/dev/null # can it be read back?
docker compose exec -T app python -c "
import sys, tarfile
with tarfile.open(fileobj=sys.stdout.buffer, mode='w|') as tar:
    tar.add('/data', '.')" >"$folder.partial/data.tar"
mv "$folder.partial" "$folder"
echo "Saved in $folder. Copy it to another machine, with your .env file."
