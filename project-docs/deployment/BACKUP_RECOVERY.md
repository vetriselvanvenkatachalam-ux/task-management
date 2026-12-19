# Backup and Recovery

## Backup policy

- **MySQL** is the transactional source of truth. Back it up with a consistent logical dump (`--single-transaction`) including routines, triggers, and events.
- **MongoDB** stores the asynchronous activity projection. Back it up separately so audit/activity history can be restored when required.
- **Redis** is a cache and rate-limit/ephemeral store. It is intentionally excluded from the primary backup set; cache data can be rebuilt. If Redis persistence becomes business-critical, define a separate persistence and recovery policy.
- Default local retention is 14 days. Set `BACKUP_RETENTION_DAYS` to a positive integer and `BACKUP_DIR` to an encrypted, access-controlled destination before scheduling backups.
- Backups contain user and application data. Keep the destination out of source control, restrict filesystem permissions, encrypt off-host copies, and never upload them to public storage.

## Create a backup

From the repository root, with Docker Compose services running:

```bash
./scripts/backup_databases.sh
```

The script creates `backups/<UTC timestamp>/` with `mysql.sql.gz`, `mongodb.archive.gz`, a manifest, and a `COMPLETE` marker. It validates both gzip streams before publishing the marker and prunes directories older than the configured retention period.

Useful overrides:

```bash
BACKUP_DIR=/mnt/secure-backups BACKUP_RETENTION_DAYS=30 ./scripts/backup_databases.sh
```

Use a mounted encrypted volume or an approved backup destination for production. The local script does not itself provide off-site replication, encryption-at-rest, point-in-time recovery, or backup monitoring.

## Restore drill (destructive)

Restore only into an isolated recovery environment. **The commands below replace data in the target databases. Do not run them against production without an approved maintenance window and a verified pre-restore backup.**

MySQL:

```bash
gzip -dc mysql.sql.gz | ./scripts/compose.sh exec -T mysql sh -c 'exec mysql -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"'
```

MongoDB:

```bash
gzip -dc mongodb.archive.gz | ./scripts/compose.sh exec -T mongodb mongorestore --drop --archive --db task_management
```

After restore, run Alembic migration checks, API health/readiness checks, and application-level data consistency tests. Confirm the activity projection is consistent with the MySQL outbox before reopening traffic.

## Production acceptance criteria

- Define and approve RPO/RTO.
- Store encrypted copies outside the application host/account.
- Schedule backups and alert on missed/failed runs or unexpected size changes.
- Perform a restore drill at least quarterly and record duration and validation results.
- Enable MySQL point-in-time recovery if the selected hosting platform supports it.
