#!/bin/sh
# Runs once, when the PostgreSQL volume is empty. Creates the role the app uses:
# it owns nothing, so row-level security applies to it.
set -eu
psql -v ON_ERROR_STOP=1 -v password="$APP_PASSWORD" --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
CREATE ROLE miam_app LOGIN PASSWORD :'password';
SQL
