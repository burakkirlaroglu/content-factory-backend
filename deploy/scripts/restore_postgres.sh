#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: $0 /path/to/postgres_backup.dump.gz"
  exit 1
fi

PROJECT_DIR="${PROJECT_DIR:-$(pwd)}"
ENV_FILE="${ENV_FILE:-.env.prod}"
BACKUP_FILE="$1"

COMPOSE_FILES="-f docker/compose/base.yml \
-f docker/compose/postgres.yml \
-f docker/compose/redis.yml \
-f docker/compose/minio.yml \
-f docker/compose/minio-init.yml \
-f docker/compose/django.yml \
-f docker/compose/workers.yml \
-f docker/compose/nginx.yml \
-f docker/compose/prod.yml"

cd "$PROJECT_DIR"

if [ ! -f "$ENV_FILE" ]; then
  echo "Env file not found: $ENV_FILE"
  exit 1
fi

if [ ! -f "$BACKUP_FILE" ]; then
  echo "Backup file not found: $BACKUP_FILE"
  exit 1
fi

set -a
source "$ENV_FILE"
set +a

if [ -z "${POSTGRES_DB:-}" ]; then
  echo "POSTGRES_DB is not set."
  exit 1
fi

if [ -z "${POSTGRES_USER:-}" ]; then
  echo "POSTGRES_USER is not set."
  exit 1
fi

echo "WARNING: This will restore database '$POSTGRES_DB'."
echo "Backup file: $BACKUP_FILE"
echo ""
echo "This can overwrite existing data."
echo ""
read -r -p "Type RESTORE to continue: " CONFIRMATION

if [ "$CONFIRMATION" != "RESTORE" ]; then
  echo "Restore cancelled."
  exit 1
fi

gunzip -c "$BACKUP_FILE" | docker compose $COMPOSE_FILES --env-file "$ENV_FILE" exec -T db \
  pg_restore \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  --clean \
  --if-exists \
  --no-owner

echo "PostgreSQL restore completed."