#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

PROJECT_DIR="${PROJECT_DIR:-$(pwd)}"
POSTGRES_BACKUP_DIR="${POSTGRES_BACKUP_DIR:-$PROJECT_DIR/backups/postgres}"
FILES_BACKUP_DIR="${FILES_BACKUP_DIR:-$PROJECT_DIR/backups/files}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"

echo "Starting full backup..."
echo "Project dir: $PROJECT_DIR"

PROJECT_DIR="$PROJECT_DIR" BACKUP_DIR="$POSTGRES_BACKUP_DIR" "$SCRIPT_DIR/backup_postgres.sh"
PROJECT_DIR="$PROJECT_DIR" BACKUP_DIR="$FILES_BACKUP_DIR" "$SCRIPT_DIR/backup_files.sh"

echo "Cleaning old backups older than $RETENTION_DAYS days..."

find "$POSTGRES_BACKUP_DIR" -type f -name "*.gz" -mtime +"$RETENTION_DAYS" -delete 2>/dev/null || true
find "$FILES_BACKUP_DIR" -type f -name "*.tar.gz" -mtime +"$RETENTION_DAYS" -delete 2>/dev/null || true

echo "All backups completed."