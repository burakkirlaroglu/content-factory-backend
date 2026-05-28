# Production Readiness Checklist

This document defines the minimum production readiness checklist for the first VPS deployment of Content Factory.

The goal is not to build a perfect production platform on day one.

The goal is to deploy a system that is:

```text
secure enough
working end-to-end
recoverable
observable enough
backup-aware
simple to operate
```

## 1. Runtime Profile

The production-like runtime is started with the following Compose chain:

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

Expected services:

```text
web
nginx
db
redis
minio
minio-init
celery-default
celery-llm
celery-audio
celery-video
```

## 2. Production Environment

The `.env.prod` file must contain real production values.

Required core values:

```text
DJANGO_SETTINGS_MODULE=config.settings.prod
SECRET_KEY
ALLOWED_HOSTS
CSRF_TRUSTED_ORIGINS
CORS_ALLOWED_ORIGINS
DEBUG=false
```

Required database values:

```text
POSTGRES_DB
POSTGRES_USER
POSTGRES_PASSWORD
POSTGRES_HOST=db
POSTGRES_PORT=5432
```

Required Celery / Redis values:

```text
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
```

Required external API values:

```text
OPENAI_API_KEY
ELEVENLABS_API_KEY
ELEVEN_VOICE_EMMA
ELEVEN_VOICE_DAVID
```

Required storage values for the current VPS MinIO setup:

```text
STORAGE_BACKEND=s3
S3_ENDPOINT_URL=http://minio:9000
S3_ACCESS_KEY_ID
S3_SECRET_ACCESS_KEY
S3_BUCKET_NAME=content-factory
S3_REGION_NAME=us-east-1
S3_USE_SSL=false
```

## 3. Local Production-Like Testing

When testing the production profile locally over HTTP, these values can be used:

```text
SECURE_SSL_REDIRECT=false
SESSION_COOKIE_SECURE=false
CSRF_COOKIE_SECURE=false
SECURE_HSTS_SECONDS=0
```

For real HTTPS production deployment, use:

```text
SECURE_SSL_REDIRECT=true
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
SECURE_HSTS_SECONDS=3600
```

Do not enable HSTS preload during the first deployment.

Recommended HSTS rollout:

```text
first deploy:      SECURE_HSTS_SECONDS=3600
after validation:  SECURE_HSTS_SECONDS=86400
later:             SECURE_HSTS_SECONDS=2592000
mature production: SECURE_HSTS_SECONDS=31536000
```

## 4. Production Compose Commands

Validate final Compose config:

```bash
make prod-config
```

Start production-like stack:

```bash
make prod-up-d
```

Stop production-like stack:

```bash
make prod-down
```

List services:

```bash
make prod-ps
```

Follow logs:

```bash
make prod-logs
```

Run production smoke test:

```bash
make prod-smoke
```

## 5. Health Checks

The following endpoints must return `200`:

```text
GET http://localhost/nginx-health
GET http://localhost/api/health/
```

Expected commands:

```bash
make prod-health
make prod-nginx-test
```

Nginx must proxy requests to Gunicorn/Django through:

```text
nginx -> web:8000
```

The application should not be tested through direct public Django runserver access in production-like mode.

## 6. Django Production Check

Run:

```bash
make prod-check
```

Critical checks:

```text
DEBUG=false
SECRET_KEY is strong
ALLOWED_HOSTS is configured
SESSION_COOKIE_SECURE is configured correctly for HTTPS production
CSRF_COOKIE_SECURE is configured correctly for HTTPS production
SECURE_SSL_REDIRECT is configured correctly for HTTPS production
HSTS rollout is intentional
```

Local production-like HTTP testing may intentionally disable HTTPS-only settings.

Real VPS production should enable HTTPS-only settings after SSL is configured.

## 7. MinIO / Storage Check

The current first VPS deployment uses MinIO from Docker Compose.

Storage smoke test:

```bash
make prod-storage-smoke
```

Expected result:

```text
Storage smoke test passed.
```

Storage expectations:

```text
web can reach minio:9000
workers can reach minio:9000
minio-init creates the bucket
bucket remains private
frontend does not directly use MinIO URLs
downloads go through backend permission-controlled endpoints
```

MinIO ports should not be publicly exposed on VPS.

Recommended binding:

```text
127.0.0.1:9000:9000
127.0.0.1:9001:9001
```

Access MinIO console over SSH tunnel:

```bash
ssh -L 9001:localhost:9001 user@server-ip
```

Then open:

```text
http://localhost:9001
```

## 8. Generated Media Flow

Content media flow must work end-to-end:

```text
create manual content
submit manual conversation
start pipeline
generate audio
generate subtitle
render video
store generated media in MinIO
download audio through backend endpoint
download subtitle through backend endpoint
download video through backend endpoint
```

Expected storage keys:

```text
contents/{content_id}/audio/audio.mp3
contents/{content_id}/subtitles/subtitle.ass
contents/{content_id}/videos/video.mp4
```

Short media flow must work end-to-end:

```text
create short
render short audio/video
store short media in MinIO
download short audio through backend endpoint
download short video through backend endpoint
```

Expected storage keys:

```text
shorts/{short_id}/audio/audio.mp3
shorts/{short_id}/videos/video.mp4
```

## 9. Auth and Permission Check

Before deployment, manually verify these rules:

```text
anonymous user cannot access protected endpoints
viewer cannot generate paid/costly media
editor can create content
editor can download own generated media
non-owner cannot download another user's generated media
admin can download all generated media
admin/devtools endpoints are not public
```

Generated media download endpoints:

```text
GET /api/contents/{content_id}/download/audio/
GET /api/contents/{content_id}/download/subtitle/
GET /api/contents/{content_id}/download/video/

GET /api/shorts/{short_id}/download/audio/
GET /api/shorts/{short_id}/download/video/
```

Frontend must treat `audio_path`, `subtitle_path`, and `video_path` as storage keys, not public URLs.

## 10. External API Check

Workers must be able to reach required external APIs:

```text
OpenAI API
ElevenLabs API
YouTube API
```

Check from containers when needed:

```bash
make prod-web-shell
```

Then:

```bash
curl -I https://api.openai.com
```

If DNS or network fails, check Docker networks and worker service networks.

Expected network behavior:

```text
web: public_net + data_net
workers: public_net + data_net
db: data_net
redis: data_net
minio: public_net + data_net
nginx: public_net
```

## 11. Backup Minimum

First production MVP must have backups for:

```text
PostgreSQL database
MinIO data
.env.prod stored securely outside Git
assets/media if server-specific overrides are used
```

`MEDIA_WORKDIR` is not a backup target.

It is temporary workspace only.

Minimum backup strategy:

```text
daily PostgreSQL dump
daily MinIO backup or volume backup
manual secure copy of .env.prod
restore command documented
```

A backup is not trusted until restore has been tested at least once.

## 12. Logs

Check logs with:

```bash
make prod-logs
```

Specific service logs:

```bash
make prod-logs-web
make prod-logs-nginx
make prod-logs-minio
make prod-logs-default
make prod-logs-llm
make prod-logs-audio
make prod-logs-video
```

Expected observations:

```text
web boots with Gunicorn
nginx does not return 502
db is healthy
redis is healthy
minio is healthy
minio-init creates bucket
celery workers consume their queues
failed pipeline steps write error_message
```

## 13. Secret Safety

Before deployment, verify secrets are not committed:

```bash
git grep -n "sk-"
git grep -n "OPENAI_API_KEY"
git grep -n "ELEVENLABS"
git grep -n "SECRET_KEY"
git grep -n "PASSWORD"
```

The following must not be committed with real values:

```text
.env
.env.prod
token.json
client_secret.json
credentials.json
```

Only example files should be committed.

## 14. Nginx

Current production-like Nginx behavior:

```text
listen on port 80
serve /static/
serve /media/ if needed
proxy all application requests to web:8000
provide /nginx-health
do not serve /outputs/
```

Important:

```text
/generated media is not public under /outputs
downloads are served through authenticated backend endpoints
```

Real VPS production with HTTPS will later add:

```text
TLS certificates
HTTP -> HTTPS redirect
real server_name
secure cookie settings
HSTS rollout
```

## 15. Deployment Acceptance Criteria

Before first VPS deployment is considered acceptable:

```text
[ ] make prod-config works
[ ] make prod-up-d works
[ ] make prod-ps shows all expected services
[ ] make prod-health returns 200
[ ] make prod-nginx-test passes
[ ] make prod-check has no unexpected critical warning
[ ] make prod-storage-smoke passes
[ ] frontend login works
[ ] content create flow works
[ ] manual conversation submit works
[ ] pipeline completes audio/subtitle/video
[ ] generated media download works
[ ] short generation works
[ ] short media download works
[ ] non-owner download returns 403
[ ] backup scripts exist
[ ] secrets are not committed
```

## 16. Can Wait Until After First Deploy

The following items are important, but can be handled after the first working deployment:

```text
Sentry integration
Telegram/Slack alerts
Grafana/Loki
presigned URL downloads
managed object storage migration
advanced permission matrix
storage cleanup/audit jobs
background asset management UI
better frontend preview players
```