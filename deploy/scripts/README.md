# Backup and Restore Scripts

These scripts are used to back up and restore Content Factory production data.

Current production-like storage architecture:

```text
PostgreSQL
  Main relational database.

MinIO
  Permanent generated media object storage.

files backup
  Small runtime files and optional server-specific assets.

MEDIA_WORKDIR
  Temporary workspace. Not backed up.

outputs/
  Not used as permanent generated media storage. Not backed up.
```

## Scripts

```text
backup_all.sh
  Runs PostgreSQL, MinIO, and files backup.

backup_postgres.sh
  Creates a compressed PostgreSQL custom-format dump.

backup_minio.sh
  Mirrors the configured MinIO bucket and archives it.

backup_files.sh
  Backs up optional runtime files such as media/, assets/, and YouTube OAuth files.

restore_postgres.sh
  Restores PostgreSQL from a compressed custom-format dump.
```

## What is backed up?

### PostgreSQL

`backup_postgres.sh` creates a compressed PostgreSQL custom-format dump.

Output example:

```text
backups/postgres/postgres_content_factory_20260525_000000.dump.gz
```

### MinIO

`backup_minio.sh` backs up the configured MinIO bucket.

Output example:

```text
backups/minio/minio_content-factory_20260525_000000.tar.gz
```

This is important because generated media is stored in MinIO.

Expected object keys:

```text
contents/{content_id}/audio/audio.mp3
contents/{content_id}/subtitles/subtitle.ass
contents/{content_id}/videos/video.mp4

shorts/{short_id}/audio/audio.mp3
shorts/{short_id}/videos/video.mp4
```

### Files

`backup_files.sh` backs up optional files if they exist:

```text
media/
assets/
config/youtube/token.json
config/youtube/client_secret.json
```

Generated media files are no longer backed up from `outputs/`.

Permanent generated media is stored through the configured storage backend.
Temporary render files are written under `MEDIA_WORKDIR` and should not be treated as backup artifacts.

## Local usage

Run from the project root:

```bash
./deploy/scripts/backup_all.sh
```

Use a custom env file:

```bash
ENV_FILE=.env.prod ./deploy/scripts/backup_all.sh
```

Use custom backup directories for the full backup:

```bash
POSTGRES_BACKUP_DIR=/tmp/content-factory-backups/postgres \
MINIO_BACKUP_DIR=/tmp/content-factory-backups/minio \
FILES_BACKUP_DIR=/tmp/content-factory-backups/files \
./deploy/scripts/backup_all.sh
```

## PostgreSQL backup only

```bash
BACKUP_DIR=/tmp/content-factory-backups/postgres \
./deploy/scripts/backup_postgres.sh
```

## MinIO backup only

```bash
BACKUP_DIR=/tmp/content-factory-backups/minio \
./deploy/scripts/backup_minio.sh
```

## Files backup only

```bash
BACKUP_DIR=/tmp/content-factory-backups/files \
./deploy/scripts/backup_files.sh
```

## Restore PostgreSQL

```bash
./deploy/scripts/restore_postgres.sh backups/postgres/postgres_content_factory_YYYYMMDD_HHMMSS.dump.gz
```

The restore command asks for confirmation.

Type:

```text
RESTORE
```

## VPS cron example

Edit crontab:

```bash
crontab -e
```

Run full backup every night at 00:00:

```cron
0 0 * * * PROJECT_DIR=/opt/content-factory ENV_FILE=.env.prod POSTGRES_BACKUP_DIR=/var/backups/content-factory/postgres MINIO_BACKUP_DIR=/var/backups/content-factory/minio FILES_BACKUP_DIR=/var/backups/content-factory/files RETENTION_DAYS=14 /opt/content-factory/deploy/scripts/backup_all.sh >> /var/log/content-factory-backup.log 2>&1
```

Recommended production backup directory:

```text
/var/backups/content-factory/
```

## Retention

`backup_all.sh` removes old backups based on `RETENTION_DAYS`.

Default:

```text
14 days
```

Override example:

```bash
RETENTION_DAYS=7 ./deploy/scripts/backup_all.sh
```

## Important notes

Backup files should not be committed to Git.

Make sure these patterns exist in `.gitignore`:

```gitignore
backups/
*.dump
*.sql
*.tar.gz
.env.prod
.env.local
config/youtube/token.json
config/youtube/client_secret.json
```

## Restore safety checklist

A backup is not complete until restore has been tested.

Before production deployment:

1. Create a PostgreSQL backup.
2. Create a MinIO backup.
3. Start the app with a clean database volume.
4. Restore the PostgreSQL backup.
5. Verify MinIO objects exist or restore/mirror them manually.
6. Run smoke tests:
   - Login
   - `/api/auth/me/`
   - Content list
   - Admin panel
   - Storage smoke
   - Generated media download if objects exist

## Suggested production flow

Daily:

```bash
./deploy/scripts/backup_all.sh
```

Before deploy:

```bash
./deploy/scripts/backup_all.sh
git pull
make prod-up-d
make prod-smoke
```

If rollback is needed:

1. Checkout the previous working commit.
2. Rebuild/restart containers.
3. Restore PostgreSQL only if the failed deployment applied destructive migrations.
4. Restore MinIO only if generated media objects were deleted or corrupted.