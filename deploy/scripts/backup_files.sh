#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="${PROJECT_DIR:-$(pwd)}"
BACKUP_DIR="${BACKUP_DIR:-$PROJECT_DIR/backups/files}"
ENV_FILE="${ENV_FILE:-.env.prod}"
TIMESTAMP="$(date +'%Y%m%d_%H%M%S')"

mkdir -p "$BACKUP_DIR"

cd "$PROJECT_DIR"

BACKUP_FILE="$BACKUP_DIR/files_${TIMESTAMP}.tar.gz"

echo "Creating files backup..."
echo "Project dir: $PROJECT_DIR"
echo "Backup file: $BACKUP_FILE"

FILES_TO_BACKUP=()

# Runtime uploaded media, if still used for non-generated files.
if [ -d "media" ]; then
  FILES_TO_BACKUP+=("media")
fi

# Source/input assets. Usually tracked in Git, but useful if server-specific overrides exist.
if [ -d "assets" ]; then
  FILES_TO_BACKUP+=("assets")
fi

# YouTube OAuth token should not be committed, but may be operationally important.
if [ -f "config/youtube/token.json" ]; then
  FILES_TO_BACKUP+=("config/youtube/token.json")
fi

# YouTube client secret is usually recoverable from Google Cloud,
# but backing it up can be useful if stored only on the server.
if [ -f "config/youtube/client_secret.json" ]; then
  FILES_TO_BACKUP+=("config/youtube/client_secret.json")
fi

if [ "${#FILES_TO_BACKUP[@]}" -eq 0 ]; then
  echo "No files found to backup. Skipping files backup."
  exit 0
fi

tar -czf "$BACKUP_FILE" "${FILES_TO_BACKUP[@]}"

echo "Files backup created: $BACKUP_FILE"