````markdown
# Backup and Restore Scripts

These scripts are used to back up and restore the Content Factory production data.

## What is backed up?

### PostgreSQL

`backup_postgres.sh` creates a compressed PostgreSQL custom-format dump.

Output example:

```text
backups/postgres/postgres_content_factory_20260525_000000.dump.gz
````

### Files

`backup_files.sh` backs up generated files if they exist:

* `media/`
* `config/youtube/token.json`

Generated media files are no longer backed up from `outputs/`.

Permanent generated media is stored through the configured storage backend.
Temporary render files are written under `MEDIA_WORKDIR` and should not be treated as backup artifacts.

Output example:

```text
backups/files/files_20260525_000000.tar.gz
```

## Local usage

Run from the project root:

```bash
./deploy/scripts/backup_all.sh
```

Use a custom env file:

```bash
ENV_FILE=.env.prod ./deploy/scripts/backup_all.sh
```

Use a custom PostgreSQL backup directory:

```bash
BACKUP_DIR=/tmp/content-factory-backups ./deploy/scripts/backup_postgres.sh
```

Use custom backup directories for the full backup:

```bash
POSTGRES_BACKUP_DIR=/tmp/content-factory-backups/postgres \
FILES_BACKUP_DIR=/tmp/content-factory-backups/files \
./deploy/scripts/backup_all.sh
```

## Restore PostgreSQL

```bash
./deploy/scripts/restore_postgres.sh backups/postgres/postgres_content_factory_YYYYMMDD_HHMMSS.dump.gz
```

The restore command asks for confirmation. Type:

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
0 0 * * * PROJECT_DIR=/opt/content-factory ENV_FILE=.env.prod RETENTION_DAYS=14 /opt/content-factory/deploy/scripts/backup_all.sh >> /var/log/content-factory-backup.log 2>&1
```

Recommended production backup directory:

```text
/var/backups/content-factory/
```

Example using production backup directories:

```cron
0 0 * * * PROJECT_DIR=/opt/content-factory ENV_FILE=.env.prod POSTGRES_BACKUP_DIR=/var/backups/content-factory/postgres FILES_BACKUP_DIR=/var/backups/content-factory/files RETENTION_DAYS=14 /opt/content-factory/deploy/scripts/backup_all.sh >> /var/log/content-factory-backup.log 2>&1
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
2. Start the app with a clean database volume.
3. Restore the backup.
4. Run migrations if needed.
5. Run smoke tests:

   * Login
   * `/api/auth/me/`
   * Content list
   * Admin panel
   * Devtools
   * Generated file access if required

## Suggested production flow

Daily:

```bash
./deploy/scripts/backup_all.sh
```

Before deploy:

```bash
./deploy/scripts/backup_all.sh
git pull
make prod-up
make prod-check
```

If rollback is needed:

1. Checkout the previous working commit.
2. Rebuild/restart containers.
3. Restore PostgreSQL only if the failed deployment applied destructive migrations.

