#!/usr/bin/env bash
set -euo pipefail

# ------------------------------------------------------------
# Content Factory - PostgreSQL Backup Script
# ------------------------------------------------------------
# Path:
#   deploy/scripts/backup_postgres
#
# Purpose:
#   Docker Compose içindeki PostgreSQL container'dan backup alır.
#   Backup dosyasını gzip ile sıkıştırır.
#   Eski backup dosyalarını retention süresine göre temizler.
#
# Cron example:
#   0 0 * * * cd /path/to/project && /usr/bin/flock -n /tmp/content_factory_pg_backup.lock ./deploy/scripts/backup_postgres >> ./backups/postgres/backup.log 2>&1
# ------------------------------------------------------------

# Script path:
# PROJECT_ROOT/deploy/scripts/backup_postgres
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Project root:
# deploy/scripts -> deploy -> project root
PROJECT_DIR="${PROJECT_DIR:-$(cd "$SCRIPT_DIR/../.." && pwd)}"

BACKUP_DIR="${BACKUP_DIR:-$PROJECT_DIR/backups/postgres}"
ENV_FILE="${ENV_FILE:-.env.prod}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
TIMESTAMP="$(date +'%Y%m%d_%H%M%S')"

COMPOSE_FILES="-f docker/compose/base.yml \
-f docker/compose/postgres.yml \
-f docker/compose/redis.yml \
-f docker/compose/minio.yml \
-f docker/compose/minio-init.yml \
-f docker/compose/django.yml \
-f docker/compose/workers.yml \
-f docker/compose/nginx.yml \
-f docker/compose/prod.yml"

mkdir -p "$BACKUP_DIR"

cd "$PROJECT_DIR"

if [ ! -f "$ENV_FILE" ]; then
  echo "[backup] Env file not found: $ENV_FILE"
  exit 1
fi

set -a
source "$ENV_FILE"
set +a

if [ -z "${POSTGRES_DB:-}" ]; then
  echo "[backup] POSTGRES_DB is not set."
  exit 1
fi

if [ -z "${POSTGRES_USER:-}" ]; then
  echo "[backup] POSTGRES_USER is not set."
  exit 1
fi

BACKUP_FILE="$BACKUP_DIR/postgres_${POSTGRES_DB}_${TIMESTAMP}.dump"

echo "[backup] Creating PostgreSQL backup..."
echo "[backup] Project dir: $PROJECT_DIR"
echo "[backup] Backup dir: $BACKUP_DIR"
echo "[backup] Backup file: $BACKUP_FILE"
echo "[backup] Retention days: $RETENTION_DAYS"

docker compose $COMPOSE_FILES --env-file "$ENV_FILE" exec -T db \
  pg_dump \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  -Fc \
  > "$BACKUP_FILE"

gzip "$BACKUP_FILE"

if [ ! -s "${BACKUP_FILE}.gz" ]; then
  echo "[backup] ERROR: Backup file is empty or missing: ${BACKUP_FILE}.gz"
  exit 1
fi

gzip -t "${BACKUP_FILE}.gz"

echo "[backup] PostgreSQL backup created: ${BACKUP_FILE}.gz"

echo "[backup] Removing backups older than ${RETENTION_DAYS} days..."
find "$BACKUP_DIR" -type f -name "postgres_${POSTGRES_DB}_*.dump.gz" -mtime +"$RETENTION_DAYS" -delete

echo "[backup] Backup completed successfully."