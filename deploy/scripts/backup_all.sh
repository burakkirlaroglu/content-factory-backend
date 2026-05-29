#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

PROJECT_DIR="${PROJECT_DIR:-$(pwd)}"
ENV_FILE="${ENV_FILE:-.env.prod}"

POSTGRES_BACKUP_DIR="${POSTGRES_BACKUP_DIR:-$PROJECT_DIR/backups/postgres}"
MINIO_BACKUP_DIR="${MINIO_BACKUP_DIR:-$PROJECT_DIR/backups/minio}"
FILES_BACKUP_DIR="${FILES_BACKUP_DIR:-$PROJECT_DIR/backups/files}"

RETENTION_DAYS="${RETENTION_DAYS:-14}"

echo "Starting full backup..."
echo "Project dir: $PROJECT_DIR"
echo "Env file: $ENV_FILE"

PROJECT_DIR="$PROJECT_DIR" \
ENV_FILE="$ENV_FILE" \
BACKUP_DIR="$POSTGRES_BACKUP_DIR" \
"$SCRIPT_DIR/backup_postgres.sh"

PROJECT_DIR="$PROJECT_DIR" \
ENV_FILE="$ENV_FILE" \
BACKUP_DIR="$MINIO_BACKUP_DIR" \
"$SCRIPT_DIR/backup_minio.sh"

PROJECT_DIR="$PROJECT_DIR" \
ENV_FILE="$ENV_FILE" \
BACKUP_DIR="$FILES_BACKUP_DIR" \
"$SCRIPT_DIR/backup_files.sh"

echo "Cleaning old backups older than $RETENTION_DAYS days..."

find "$POSTGRES_BACKUP_DIR" -type f -name "*.gz" -mtime +"$RETENTION_DAYS" -delete 2>/dev/null || true
find "$MINIO_BACKUP_DIR" -type f -name "*.tar.gz" -mtime +"$RETENTION_DAYS" -delete 2>/dev/null || true
find "$FILES_BACKUP_DIR" -type f -name "*.tar.gz" -mtime +"$RETENTION_DAYS" -delete 2>/dev/null || true

echo "All backups completed."