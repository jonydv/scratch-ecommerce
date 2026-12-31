#!/bin/sh
# Restores a copy into an empty database and compares it with the original.
# Needs DATABASE_URL (the original), RESTORE_URL (empty, thrown away afterwards) and
# BACKUP_PASSPHRASE. Run it while nothing writes to the original, or the totals differ.
set -eu
: "${DATABASE_URL:?}" "${RESTORE_URL:?}" "${BACKUP_PASSPHRASE:?}"
file="${1:?usage: restore-check.sh FILE}"

plain="$(mktemp)"
trap 'rm -f "$plain"' EXIT
openssl enc -d -aes-256-cbc -pbkdf2 -pass env:BACKUP_PASSPHRASE -in "$file" -out "$plain"
pg_restore --no-owner --exit-on-error --dbname="$RESTORE_URL" "$plain"

# Rows of every table, and the money of the orders.
totals() {
    psql --no-psqlrc --tuples-only --no-align --set=ON_ERROR_STOP=1 "$1" <<'SQL'
SELECT table_name || ' ' || (xpath('/row/c/text()', query_to_xml(
         format('SELECT count(*) AS c FROM %I', table_name), false, true, '')))[1]::text
  FROM information_schema.tables
 WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
 ORDER BY table_name;
SELECT 'orders_total_cents ' || coalesce(sum(total_cents), 0) FROM orders;
SQL
}

original="$(totals "$DATABASE_URL")"
restored="$(totals "$RESTORE_URL")"
if [ "$original" != "$restored" ]; then
    echo "The copy does not match the original:"
    printf '%s\n' "$original" > /tmp/original
    printf '%s\n' "$restored" > /tmp/restored
    diff /tmp/original /tmp/restored || true
    exit 1
fi
echo "Restored and equal: $(printf '%s\n' "$original" | wc -l) totals compared."
