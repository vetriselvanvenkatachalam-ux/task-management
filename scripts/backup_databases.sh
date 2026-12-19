#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE=("$ROOT/scripts/compose.sh")
BACKUP_ROOT="${BACKUP_DIR:-$ROOT/backups}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DEST="$BACKUP_ROOT/$STAMP"

if ! command -v docker >/dev/null 2>&1; then
  echo "ERROR: docker is required" >&2; exit 1
fi
if ! [[ "$RETENTION_DAYS" =~ ^[0-9]+$ ]] || (( RETENTION_DAYS < 1 )); then
  echo "ERROR: BACKUP_RETENTION_DAYS must be a positive integer" >&2; exit 1
fi
if ! docker info >/dev/null 2>&1; then
  echo "ERROR: Docker daemon is not available" >&2; exit 1
fi

mkdir -p "$DEST"
cleanup() {
  local code=$?
  if (( code != 0 )); then
    echo "Backup failed; incomplete directory retained for inspection: $DEST" >&2
  fi
}
trap cleanup EXIT

"${COMPOSE[@]}" ps --status running --services | grep -qx mysql || { echo "ERROR: mysql service is not running" >&2; exit 1; }
"${COMPOSE[@]}" ps --status running --services | grep -qx mongodb || { echo "ERROR: mongodb service is not running" >&2; exit 1; }

# MySQL is the transactional source of truth. The password is read inside the container.
"${COMPOSE[@]}" exec -T mysql sh -c 'exec mysqldump --single-transaction --routines --triggers --events --hex-blob --default-character-set=utf8mb4 -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"' | gzip -9 > "$DEST/mysql.sql.gz"
gzip -t "$DEST/mysql.sql.gz"
test -s "$DEST/mysql.sql.gz"

# MongoDB contains the asynchronous activity projection; preserve it for recovery/audit.
"${COMPOSE[@]}" exec -T mongodb sh -c 'exec mongodump --archive --db task_management' | gzip -9 > "$DEST/mongodb.archive.gz"
gzip -t "$DEST/mongodb.archive.gz"
test -s "$DEST/mongodb.archive.gz"

cat > "$DEST/manifest.txt" <<MANIFEST
created_at_utc=$STAMP
mysql_database=task_management
mongodb_database=task_management
mysql_backup=mysql.sql.gz
mongodb_backup=mongodb.archive.gz
integrity=gzip -t passed for both archives
MANIFEST

# Publish a completion marker only after both backups pass integrity checks.
touch "$DEST/COMPLETE"
find "$BACKUP_ROOT" -mindepth 1 -maxdepth 1 -type d -mtime "+$RETENTION_DAYS" ! -path "$DEST" -exec rm -rf -- {} +
trap - EXIT
printf 'Backup completed: %s\n' "$DEST"
du -h "$DEST"/*
