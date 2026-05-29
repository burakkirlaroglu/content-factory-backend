#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="${PROJECT_DIR:-$(pwd)}"
BACKUP_DIR="${BACKUP_DIR:-$PROJECT_DIR/backups/minio}"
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

if [ -z "${S3_ACCESS_KEY_ID:-}" ]; then
  echo "S3_ACCESS_KEY_ID is not set."
  exit 1
fi

if [ -z "${S3_SECRET_ACCESS_KEY:-}" ]; then
  echo "S3_SECRET_ACCESS_KEY is not set."
  exit 1
fi

if [ -z "${S3_BUCKET_NAME:-}" ]; then
  echo "S3_BUCKET_NAME is not set."
  exit 1
fi

WORK_DIR="$BACKUP_DIR/minio_${S3_BUCKET_NAME}_${TIMESTAMP}"
ARCHIVE_FILE="$BACKUP_DIR/minio_${S3_BUCKET_NAME}_${TIMESTAMP}.tar.gz"

mkdir -p "$WORK_DIR"

echo "Creating MinIO backup..."
echo "Project dir: $PROJECT_DIR"
echo "Bucket: $S3_BUCKET_NAME"
echo "Work dir: $WORK_DIR"
echo "Archive file: $ARCHIVE_FILE"

docker compose $COMPOSE_FILES --env-file "$ENV_FILE" run --rm \
  --entrypoint /bin/sh \
  minio-init \
  -c "
    mc alias set backup http://minio:9000 \"$S3_ACCESS_KEY_ID\" \"$S3_SECRET_ACCESS_KEY\" &&
    mc mirror --overwrite backup/\"$S3_BUCKET_NAME\" /backup
  " \
  >/tmp/content_factory_minio_backup.log

# The minio-init container filesystem is ephemeral, so use docker cp-like direct
# host mounting is not available here. Instead, use an mc container with a bind mount.
rm -rf "$WORK_DIR"

docker run --rm \
  --network content-factory_public_net \
  -e S3_ACCESS_KEY_ID="$S3_ACCESS_KEY_ID" \
  -e S3_SECRET_ACCESS_KEY="$S3_SECRET_ACCESS_KEY" \
  -e S3_BUCKET_NAME="$S3_BUCKET_NAME" \
  -v "$WORK_DIR:/backup" \
  minio/mc:RELEASE.2025-04-16T18-13-26Z \
  sh -c "
    mc alias set backup http://minio:9000 \"\$S3_ACCESS_KEY_ID\" \"\$S3_SECRET_ACCESS_KEY\" &&
    mc mirror --overwrite backup/\"\$S3_BUCKET_NAME\" /backup
  "

tar -czf "$ARCHIVE_FILE" -C "$WORK_DIR" .

rm -rf "$WORK_DIR"

echo "MinIO backup created: $ARCHIVE_FILE"