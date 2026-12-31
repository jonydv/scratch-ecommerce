# Copies of the database

`backup.sh` writes an encrypted copy and `restore-check.sh` restores it into an empty database
and compares the rows of every table and the money of the orders.

Try it against the local database, from the repository root, in PowerShell:

```powershell
docker build -t store-backup infra/backup
docker compose exec -T db createdb -U store restore_check
$env:BACKUP_PASSPHRASE = "only for this local try"
docker run --rm --network store_default `
  -e BACKUP_PASSPHRASE `
  -e DATABASE_URL=postgresql://store:local-only@db:5432/store `
  -e RESTORE_URL=postgresql://store:local-only@db:5432/restore_check `
  store-backup sh -c "backup.sh /tmp/copy && restore-check.sh /tmp/copy"
docker compose exec -T db dropdb -U store restore_check
```

## Not done yet

- Running it every day and keeping the copies outside Google Cloud and Neon (for example R2).
  It needs the accounts, and a decision about which scheduled job runs it.
- An alert when a copy does not finish.
- Who keeps the passphrase. Without it the copies cannot be read.
