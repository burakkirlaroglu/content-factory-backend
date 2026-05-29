#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="${PROJECT_DIR:-$(pwd)}"
BACKUP_DIR="${BACKUP_DIR:-$PROJECT_DIR/backups/postgres}"
ENV_FILE="${ENV_FILE:-.env.prod}"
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
  echo "Env file not found: $ENV_FILE"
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

BACKUP_FILE="$BACKUP_DIR/postgres_${POSTGRES_DB}_${TIMESTAMP}.dump"

echo "Creating PostgreSQL backup..."
echo "Project dir: $PROJECT_DIR"
echo "Backup file: $BACKUP_FILE"

docker compose $COMPOSE_FILES --env-file "$ENV_FILE" exec -T db \
  pg_dump \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  -Fc \
  > "$BACKUP_FILE"

gzip "$BACKUP_FILE"

echo "PostgreSQL backup created: ${BACKUP_FILE}.gz"