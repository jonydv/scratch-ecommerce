#!/bin/sh
# Writes an encrypted copy of the database to the file given.
# Needs DATABASE_URL and BACKUP_PASSPHRASE. Neither is printed.
set -eu
: "${DATABASE_URL:?}" "${BACKUP_PASSPHRASE:?}"
file="${1:?usage: backup.sh FILE}"

# Through a file first: in a pipe, a dump that fails would still leave a copy that looks fine.
plain="$(mktemp)"
trap 'rm -f "$plain"' EXIT
pg_dump --format=custom --no-owner --file="$plain" "$DATABASE_URL"
openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:BACKUP_PASSPHRASE -in "$plain" -out "$file"
