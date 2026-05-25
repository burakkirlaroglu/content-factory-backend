# `docs/en/deployment-runbook.md`

````markdown
# Content Factory Deployment Runbook

This document describes the manual deployment flow for Content Factory.

The current deployment target is a single Ubuntu VPS using Docker Compose.

## Deployment Philosophy

Content Factory is deployed as a production-like but cost-conscious Docker Compose stack.

The current approach intentionally avoids Kubernetes and managed cloud complexity.

Primary goals:

- Safe solo-developer deployment
- Clear rollback path
- Explicit backups before risky changes
- Docker Compose based runtime
- Separate web and worker processes
- Production-grade habits without overengineering

## Runtime Services

The production Compose stack includes:

- `nginx`
- `web`
- `celery-default`
- `celery-llm`
- `celery-audio`
- `celery-video`
- `db`
- `redis`

Worker queue mapping:

```text
default -> orchestration and lightweight tasks
llm     -> LLM/script/metadata generation
audio   -> TTS/audio generation
video   -> subtitle/video rendering
````

## Required Files

Production requires:

```text
.env.prod
docker/compose/*.yml
deploy/nginx/default.conf
deploy/scripts/*.sh
```

Never commit real production secrets.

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
```

## First-Time VPS Setup

### 1. Create deploy directory

```bash
sudo mkdir -p /opt/content-factory
sudo chown -R $USER:$USER /opt/content-factory
```

### 2. Clone repository

```bash
cd /opt/content-factory
git clone <repo-url> .
```

### 3. Create production env file

```bash
cp .env.prod.example .env.prod
nano .env.prod
```

For the first HTTP smoke test before SSL, these can temporarily stay false:

```env
SECURE_SSL_REDIRECT=false
SESSION_COOKIE_SECURE=false
CSRF_COOKIE_SECURE=false
```

After HTTPS is configured, set them to true.

### 4. Create backup directories

```bash
sudo mkdir -p /var/backups/content-factory/postgres
sudo mkdir -p /var/backups/content-factory/files
sudo chown -R $USER:$USER /var/backups/content-factory
```

## Deploy

### 1. Pull latest code

```bash
cd /opt/content-factory
git pull
```

### 2. Build and start services

```bash
make prod-up
```

### 3. Check service status

```bash
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

Expected:

```text
nginx -> healthy
web   -> healthy
db    -> healthy
redis -> healthy
```

### 4. Run Django check

```bash
make prod-check
```

### 5. Run migrations

Migrations are not executed automatically on web container startup.
Run migrations explicitly during deployment.

```bash
make prod-migrate
```

### 6. Collect static files

If collectstatic is not already handled by the web startup command:

```bash
make prod-collectstatic
```

## Smoke Tests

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
  "status": "ok",
  "app": "content-factory",
  "checks": {
    "database": "ok",
    "redis": "ok"
  }
}
```

### Admin

```bash
curl -i http://localhost/admin/
```

Expected:

```text
200, 302, or admin login HTML
```

### Login

```bash
curl -i \
  -X POST http://localhost/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin_user",
    "password": "testpass123"
  }'
```

Expected:

```json
{
  "access": "...",
  "refresh": "...",
  "user": {
    "id": 1,
    "username": "admin_user",
    "email": "...",
    "role": "admin",
    "is_generation_enabled": true
  }
}
```

### Current user

```bash
export ACCESS_TOKEN="<access-token>"

curl -i \
  http://localhost/api/auth/me/ \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

### Content list

```bash
curl -i \
  http://localhost/api/contents/ \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

## Backup Before Deploy

Before risky deploys, run:

```bash
PROJECT_DIR=/opt/content-factory \
ENV_FILE=.env.prod \
POSTGRES_BACKUP_DIR=/var/backups/content-factory/postgres \
FILES_BACKUP_DIR=/var/backups/content-factory/files \
RETENTION_DAYS=14 \
./deploy/scripts/backup_all.sh
```

Backup files should appear under:

```text
/var/backups/content-factory/postgres
/var/backups/content-factory/files
```

## Restore PostgreSQL

Use only when needed.

```bash
PROJECT_DIR=/opt/content-factory \
ENV_FILE=.env.prod \
./deploy/scripts/restore_postgres.sh /var/backups/content-factory/postgres/<backup-file>.dump.gz
```

The script asks for confirmation:

```text
RESTORE
```

## Cron Backup

Edit crontab:

```bash
crontab -e
```

Daily backup at midnight:

```cron
0 0 * * * PROJECT_DIR=/opt/content-factory ENV_FILE=.env.prod POSTGRES_BACKUP_DIR=/var/backups/content-factory/postgres FILES_BACKUP_DIR=/var/backups/content-factory/files RETENTION_DAYS=14 /opt/content-factory/deploy/scripts/backup_all.sh >> /var/log/content-factory-backup.log 2>&1
```

Check logs:

```bash
tail -f /var/log/content-factory-backup.log
```

## Rollback

### 1. Identify previous working commit

```bash
git log --oneline -10
```

### 2. Checkout previous commit

```bash
git checkout <commit-hash>
```

### 3. Restart stack

```bash
make prod-up
```

### 4. Run smoke tests

```bash
curl -i http://localhost/api/health/
curl -i http://localhost/admin/
```

### 5. Database rollback warning

If the failed deploy applied destructive migrations, code rollback alone may not be enough.

Use PostgreSQL restore only if needed:

```bash
./deploy/scripts/restore_postgres.sh <backup-file>.dump.gz
```

## Production HTTPS Checklist

After domain and SSL are configured:

```env
SECURE_SSL_REDIRECT=true
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
```

Update:

```env
ALLOWED_HOSTS=example.com,www.example.com
CSRF_TRUSTED_ORIGINS=https://example.com,https://www.example.com
CORS_ALLOWED_ORIGINS=https://example.com,https://www.example.com
```

Then recreate:

```bash
make prod-down
make prod-up
```

## Operational Notes

### Nginx health

Nginx container healthcheck should validate Nginx config/process, not Django upstream.

Recommended:

```yaml
healthcheck:
  test: ["CMD-SHELL", "nginx -t >/dev/null 2>&1 || exit 1"]
```

### Web health

Web healthcheck should use:

```text
/api/health/
```

This validates:

* Django is running
* Database is reachable
* Redis is reachable

### Outputs and generated files

Generated media files are stored in:

```text
outputs/
media/
```

The pipeline validates generated files with `FileOutputGuard`.

A DB path alone is not considered enough. The file must physically exist and be non-empty.

## Manual Post-Deploy Checklist

Run after each deploy:

```text
[ ] docker ps shows healthy containers
[ ] /nginx-health returns 200
[ ] /api/health/ returns 200
[ ] admin page opens
[ ] login works
[ ] /api/auth/me/ works
[ ] content list works
[ ] Celery workers are running
[ ] Redis is reachable
[ ] PostgreSQL is reachable
[ ] Static files load
[ ] No critical errors in logs
```

Logs:

```bash
make prod-logs
```

Or specific service:

```bash
docker compose <compose-files> --env-file .env.prod logs -f web
docker compose <compose-files> --env-file .env.prod logs -f celery-video
docker compose <compose-files> --env-file .env.prod logs -f nginx
```