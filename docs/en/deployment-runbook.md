# Content Factory Deployment Runbook

This document describes the manual deployment and operation flow for Content Factory.

Current target environment:

```text
single Ubuntu VPS using Docker Compose
```

For server preparation, see:

```text
docs/en/vps-setup.md
```

## Deployment Approach

Content Factory is deployed as a production-like but cost-conscious Docker Compose stack.

Kubernetes or unnecessary cloud complexity is intentionally avoided at this stage.

Main goals:

- Safe deployment for a solo developer
- Clear rollback flow
- Explicit backup step before risky changes
- Docker Compose based runtime
- Separate web and worker processes
- MinIO/S3-compatible storage for generated media
- Production-grade habits without overengineering

## Runtime Services

Production Compose stack contains:

```text
nginx
web
celery-default
celery-llm
celery-audio
celery-video
db
redis
minio
minio-init
```

Worker queue mapping:

```text
default -> orchestration and lightweight tasks
llm     -> LLM/script/metadata generation
audio   -> TTS/audio generation
video   -> subtitle/video rendering
```

Storage:

```text
minio      -> S3-compatible object storage
minio-init -> bucket bootstrap
```

## Compose Profile

Production-like runtime uses the following Compose chain:

```text
base.yml
postgres.yml
redis.yml
minio.yml
minio-init.yml
django.yml
workers.yml
nginx.yml
prod.yml
```

Makefile helpers:

```bash
make prod-config
make prod-up-d
make prod-down
make prod-ps
make prod-logs
make prod-smoke
```

## Required Files

Production requires:

```text
.env.prod
docker/compose/*.yml
deploy/nginx/default.conf
deploy/scripts/*.sh
assets/media/*
```

Real production secrets must never be committed.

Required secret/config values:

```text
SECRET_KEY
ALLOWED_HOSTS
CSRF_TRUSTED_ORIGINS
CORS_ALLOWED_ORIGINS

POSTGRES_DB
POSTGRES_USER
POSTGRES_PASSWORD

OPENAI_API_KEY
ELEVENLABS_API_KEY
ELEVEN_VOICE_EMMA
ELEVEN_VOICE_DAVID

YOUTUBE_CLIENT_SECRET_FILE
YOUTUBE_TOKEN_FILE

S3_ACCESS_KEY_ID
S3_SECRET_ACCESS_KEY
S3_BUCKET_NAME
```

## First VPS Setup

If the VPS is not prepared yet, start with:

```text
docs/en/vps-setup.md
```

Summary:

```bash
sudo mkdir -p /opt/content-factory
sudo chown -R deploy:deploy /opt/content-factory

cd /opt/content-factory
git clone <repo-url> .
cp .env.prod.example .env.prod
nano .env.prod
```

If PostgreSQL uses an external volume:

```bash
docker volume create content_factory_postgres_data
```

Backup directories:

```bash
sudo mkdir -p /var/backups/content-factory/postgres
sudo mkdir -p /var/backups/content-factory/minio
sudo mkdir -p /var/backups/content-factory/files
sudo chown -R deploy:deploy /var/backups/content-factory
```

## Production Env

Core `.env.prod` values:

```text
DJANGO_SETTINGS_MODULE=config.settings.prod
DEBUG=false
SECRET_KEY
ALLOWED_HOSTS
CSRF_TRUSTED_ORIGINS
CORS_ALLOWED_ORIGINS
```

For MinIO running inside the VPS Compose stack:

```text
STORAGE_BACKEND=s3
S3_ENDPOINT_URL=http://minio:9000
S3_PUBLIC_ENDPOINT_URL=http://localhost:9000
S3_ACCESS_KEY_ID
S3_SECRET_ACCESS_KEY
S3_BUCKET_NAME=content-factory
S3_REGION_NAME=us-east-1
S3_USE_SSL=false
```

During HTTP smoke testing:

```env
SECURE_SSL_REDIRECT=false
SESSION_COOKIE_SECURE=false
CSRF_COOKIE_SECURE=false
SECURE_HSTS_SECONDS=0
```

After HTTPS:

```env
SECURE_SSL_REDIRECT=true
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
SECURE_HSTS_SECONDS=3600
SECURE_HSTS_INCLUDE_SUBDOMAINS=false
SECURE_HSTS_PRELOAD=false
```

## Deploy

### 1. Pull latest code

```bash
cd /opt/content-factory
git pull
```

### 2. Validate Compose config

```bash
make prod-config
```

Verify:

```text
web -> config.settings.prod
celery-* -> config.settings.prod
minio service exists
minio-init service exists
nginx service exists
STORAGE_BACKEND=s3
S3_ENDPOINT_URL=http://minio:9000
```

### 3. Build and start services

```bash
make prod-up-d
```

### 4. Check service status

```bash
make prod-ps
```

Expected:

```text
nginx
web
db
redis
minio
celery-default
celery-llm
celery-audio
celery-video
```

### 5. Migrations and static files

The current MVP production command runs the following during web startup:

```text
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn config.wsgi:application
```

Therefore, normal deployment does not require separate migration/static commands.

If manual execution is needed:

```bash
make prod-migrate
make prod-collectstatic
```

## Smoke Tests

Single command:

```bash
make prod-smoke
```

Separate commands:

```bash
make prod-health
make prod-nginx-test
make prod-check
make prod-storage-smoke
```

### Nginx health

```bash
curl -i http://localhost/nginx-health
```

Expected:

```text
HTTP/1.1 200 OK
```

### App health

```bash
curl -i http://localhost/api/health/
```

Expected:

```json
{
  "status": "ok"
}
```

### Nginx config

```bash
make prod-nginx-test
```

Expected:

```text
nginx: configuration file /etc/nginx/nginx.conf test is successful
```

### Django deploy check

```bash
make prod-check
```

Some HTTPS warnings may appear during HTTP smoke testing.

Before HTTPS, these can be intentionally accepted:

```text
SECURE_SSL_REDIRECT=false
SESSION_COOKIE_SECURE=false
CSRF_COOKIE_SECURE=false
SECURE_HSTS_SECONDS=0
```

After real HTTPS, enable these settings.

### Storage smoke test

```bash
make prod-storage-smoke
```

Expected:

```text
Storage smoke test passed.
```

This validates:

```text
upload
exists
get_url
presigned URL generation
download
downloaded content validation
```

## Admin and Test Users

Create superuser:

```bash
make prod-createsuperuser
```

Editor/viewer test users may also be created.

Roles to test:

```text
admin
editor
viewer
```

Rules:

```text
admin -> can download all generated media
editor -> can download own content media
viewer -> cannot generate
non-owner -> cannot download another user's media
```

## API Smoke Test

Role-based API smoke script can be used:

```bash
API_BASE_URL=http://localhost \
AUTH_LOGIN_PATH=/api/auth/login/ \
ADMIN_USERNAME=admin \
ADMIN_PASSWORD='AdminPass123!' \
EDITOR_USERNAME=editor \
EDITOR_PASSWORD='EditorPass123!' \
VIEWER_USERNAME=viewer \
VIEWER_PASSWORD='ViewerPass123!' \
CONTENT_ID=1 \
SHORT_ID=1 \
python scripts/api_smoke_test.py
```

Expected:

```text
login works
health endpoints pass
content endpoints pass
download endpoints return role-appropriate 200/403/404
summary failed=0
```

## Generated Media Flow

Generated media is no longer public under `/outputs`.

Permanent generated media is stored in MinIO/S3-compatible storage.

Temporary files:

```text
MEDIA_WORKDIR=/tmp/content-factory
```

Storage key examples:

```text
contents/{content_id}/audio/audio.mp3
contents/{content_id}/subtitles/subtitle.ass
contents/{content_id}/videos/video.mp4

shorts/{short_id}/audio/audio.mp3
shorts/{short_id}/videos/video.mp4
```

Download endpoints:

```text
GET /api/contents/{content_id}/download/audio/
GET /api/contents/{content_id}/download/subtitle/
GET /api/contents/{content_id}/download/video/

GET /api/shorts/{short_id}/download/audio/
GET /api/shorts/{short_id}/download/video/
```

Frontend must not treat `audio_path`, `subtitle_path`, or `video_path` as public URLs.

These values should be treated as storage keys.

## MinIO Operation

MinIO must not be public.

Recommended port binding:

```text
127.0.0.1:9000:9000
127.0.0.1:9001:9001
```

Console access:

```bash
ssh -L 9001:localhost:9001 deploy@YOUR_SERVER_IP
```

Then open locally:

```text
http://localhost:9001
```

Bucket:

```text
content-factory
```

The bucket must remain private.

Frontend must not directly use MinIO URLs.

## Pre-Deploy Backup

Before risky deploys, take a backup.

Minimum backup targets:

```text
PostgreSQL database
MinIO data
secure manual copy of .env.prod
assets/media if server-specific overrides are used
```

Backup directories:

```text
/var/backups/content-factory/postgres
/var/backups/content-factory/minio
/var/backups/content-factory/files
```

`MEDIA_WORKDIR` is not a backup target.

`outputs/` is not a backup target.

## PostgreSQL Backup

Example manual backup:

```bash
cd /opt/content-factory

docker compose \
  --env-file .env.prod \
  -f docker/compose/base.yml \
  -f docker/compose/postgres.yml \
  -f docker/compose/redis.yml \
  -f docker/compose/minio.yml \
  -f docker/compose/minio-init.yml \
  -f docker/compose/django.yml \
  -f docker/compose/workers.yml \
  -f docker/compose/nginx.yml \
  -f docker/compose/prod.yml \
  exec -T db pg_dump \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  -Fc | gzip > /var/backups/content-factory/postgres/content_factory_$(date +%F_%H%M).dump.gz
```

If backup scripts exist, prefer them.

## MinIO Backup

Initial MVP options:

```text
Docker volume backup
mc mirror
provider-level snapshot
```

Since MinIO runs on the same VPS disk, VPS disk loss can remove both the app and generated media.

For serious production, managed object storage is recommended.

For the first stage, MinIO is acceptable, but backup must not be forgotten.

## Cron Backup

Open crontab:

```bash
crontab -e
```

Example daily backup at 00:00:

```cron
0 0 * * * PROJECT_DIR=/opt/content-factory ENV_FILE=.env.prod POSTGRES_BACKUP_DIR=/var/backups/content-factory/postgres FILES_BACKUP_DIR=/var/backups/content-factory/files RETENTION_DAYS=14 /opt/content-factory/deploy/scripts/backup_all.sh >> /var/log/content-factory-backup.log 2>&1
```

Backup scripts must match the current storage architecture.

Generated media backup should target MinIO, not `outputs/`.

## PostgreSQL Restore

Use only when needed.

Example:

```bash
PROJECT_DIR=/opt/content-factory \
ENV_FILE=.env.prod \
./deploy/scripts/restore_postgres.sh /var/backups/content-factory/postgres/<backup-file>.dump.gz
```

Restore can be destructive.

Take another backup before restoring.

## Rollback

### 1. Find previous working commit

```bash
git log --oneline -10
```

### 2. Checkout previous commit

```bash
git checkout <commit-hash>
```

### 3. Restart stack

```bash
make prod-up-d
```

### 4. Run smoke tests

```bash
make prod-smoke
```

### 5. Database rollback warning

If a failed deployment ran destructive migrations, code rollback may not be enough.

Use PostgreSQL restore only if necessary.

## Production HTTPS Checklist

After domain and SSL are configured:

```env
SECURE_SSL_REDIRECT=true
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
SECURE_HSTS_SECONDS=3600
SECURE_HSTS_INCLUDE_SUBDOMAINS=false
SECURE_HSTS_PRELOAD=false
```

Update:

```env
ALLOWED_HOSTS=example.com,www.example.com
CSRF_TRUSTED_ORIGINS=https://example.com,https://www.example.com
CORS_ALLOWED_ORIGINS=https://example.com,https://www.example.com
```

Restart:

```bash
make prod-down
make prod-up-d
```

Verify:

```bash
make prod-health
make prod-check
```

## Operational Notes

### Nginx health

Nginx container healthcheck verifies Nginx process/config state.

Endpoint:

```text
/nginx-health
```

### Web health

Web healthcheck uses:

```text
/api/health/
```

This endpoint verifies:

- Django is running
- Database is reachable
- Redis is reachable

### Generated media

Correct flow:

```text
FFmpeg/TTS/subtitle temp file -> MEDIA_WORKDIR
upload -> GeneratedMediaStorageService
permanent object -> MinIO
download -> backend permission endpoint
```

Wrong flow:

```text
public /outputs serving
frontend direct file path usage
direct MinIO public bucket access
```

## Manual Post-Deploy Checklist

After every deploy, check:

```text
[ ] make prod-ps shows healthy containers
[ ] /nginx-health returns 200
[ ] /api/health/ returns 200
[ ] make prod-nginx-test passes
[ ] make prod-storage-smoke passes
[ ] admin page opens
[ ] login works
[ ] /api/auth/me/ works
[ ] content list works
[ ] manual content can be created
[ ] pipeline generates audio/subtitle/video
[ ] generated media download works
[ ] short generation works
[ ] short media download works
[ ] Celery workers are running
[ ] Redis is reachable
[ ] PostgreSQL is reachable
[ ] MinIO is reachable
[ ] Static files load
[ ] logs have no critical error
```

Logs:

```bash
make prod-logs
```

Specific services:

```bash
make prod-logs-web
make prod-logs-nginx
make prod-logs-minio
make prod-logs-default
make prod-logs-llm
make prod-logs-audio
make prod-logs-video
```

## Can Wait Until After First Deploy

The following items are important but can wait until after the first working deployment:

```text
Sentry
Telegram/Slack alerts
Grafana/Loki
presigned URL downloads
managed object storage migration
advanced permission matrix
storage cleanup/audit jobs
background asset management UI
better frontend preview players
```