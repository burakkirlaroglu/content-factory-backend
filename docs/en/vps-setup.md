# Content Factory VPS Setup Guide

This document describes the initial server setup process for running Content Factory on a single Ubuntu VPS.

The goal is to create a secure, practical, solo-developer-friendly VPS setup.

This document focuses on server preparation:

```text
SSH
firewall
Docker Engine
deploy user
project directory
repository clone
.env.prod preparation
initial production-like stack verification
```

For application deployment, rollback, smoke testing, and maintenance, see:

```text
docs/en/deployment-runbook.md
```

## Target Architecture

Initial deployment target:

```text
Ubuntu VPS
Docker Engine
Docker Compose
Nginx container
Django/Gunicorn web container
Celery worker containers
PostgreSQL container
Redis container
MinIO container
MinIO bucket bootstrap container
```

Kubernetes or unnecessary cloud complexity is intentionally avoided at this stage.

Initial target:

```text
single VPS
single repository
Docker Compose
private MinIO bucket
backend permission-controlled download endpoints
```

## Recommended VPS Size

Minimum usable:

```text
2 vCPU
4 GB RAM
80 GB SSD
```

More comfortable starting point:

```text
4 vCPU
8 GB RAM
160 GB SSD
```

Why:

- FFmpeg rendering consumes CPU.
- Celery workers run in parallel.
- PostgreSQL, Redis, Django, Nginx, MinIO, and workers run on the same machine.
- Generated media files grow on VPS disk through MinIO.
- Even with low initial traffic, render jobs are resource-intensive.

## First Server Login

Connect as root or the user provided by the VPS provider:

```bash
ssh root@YOUR_SERVER_IP
```

Update system packages:

```bash
sudo apt update
sudo apt upgrade -y
```

Install basic tools:

```bash
sudo apt install -y \
  curl \
  git \
  ufw \
  ca-certificates \
  gnupg \
  lsb-release \
  nano \
  htop
```

## Create Deploy User

Create a dedicated deploy user:

```bash
sudo adduser deploy
sudo usermod -aG sudo deploy
```

Switch to the deploy user:

```bash
su - deploy
```

## SSH Key Setup

Copy your local SSH key to the VPS:

```bash
ssh-copy-id deploy@YOUR_SERVER_IP
```

Test login:

```bash
ssh deploy@YOUR_SERVER_IP
```

Do not disable password login until SSH key login is confirmed.

## SSH Hardening

Open SSH config:

```bash
sudo nano /etc/ssh/sshd_config
```

Recommended settings:

```text
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
```

Restart SSH:

```bash
sudo systemctl restart ssh
```

Do not close your current SSH session.

Test from a new terminal:

```bash
ssh deploy@YOUR_SERVER_IP
```

Continue only if the new login works.

## Firewall Setup

Allow SSH before enabling UFW:

```bash
sudo ufw allow OpenSSH
```

Allow HTTP and HTTPS:

```bash
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
```

Enable UFW:

```bash
sudo ufw enable
```

Check status:

```bash
sudo ufw status verbose
```

Expected open ports:

```text
22/tcp or OpenSSH
80/tcp
443/tcp
```

MinIO ports must not be publicly exposed.

The following ports must not be reachable from the internet:

```text
9000
9001
5432
6379
8000
```

Use SSH tunnel when MinIO console access is required:

```bash
ssh -L 9001:localhost:9001 deploy@YOUR_SERVER_IP
```

Then open locally:

```text
http://localhost:9001
```

## Docker Engine Installation

Use Docker Engine on VPS, not Docker Desktop.

Install Docker Engine using Docker's official apt repository flow.

Install starting packages:

```bash
sudo apt update
sudo apt install -y ca-certificates curl
```

Create keyrings directory:

```bash
sudo install -m 0755 -d /etc/apt/keyrings
```

Add Docker GPG key:

```bash
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
  -o /etc/apt/keyrings/docker.asc

sudo chmod a+r /etc/apt/keyrings/docker.asc
```

Add Docker repository:

```bash
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
```

Install Docker:

```bash
sudo apt update

sudo apt install -y \
  docker-ce \
  docker-ce-cli \
  containerd.io \
  docker-buildx-plugin \
  docker-compose-plugin
```

Verify:

```bash
docker --version
docker compose version
```

Add deploy user to Docker group:

```bash
sudo usermod -aG docker deploy
```

Log out and back in:

```bash
exit
ssh deploy@YOUR_SERVER_IP
```

Test Docker:

```bash
docker run hello-world
```

## Create Project Directory

```bash
sudo mkdir -p /opt/content-factory
sudo chown -R deploy:deploy /opt/content-factory
```

Clone the repository:

```bash
cd /opt/content-factory
git clone <repo-url> .
```

## Create Production Env File

```bash
cp .env.prod.example .env.prod
nano .env.prod
```

Required core values:

```text
DJANGO_SETTINGS_MODULE=config.settings.prod
SECRET_KEY
DEBUG=false

ALLOWED_HOSTS
CSRF_TRUSTED_ORIGINS
CORS_ALLOWED_ORIGINS
```

Database:

```text
POSTGRES_DB
POSTGRES_USER
POSTGRES_PASSWORD
POSTGRES_HOST=db
POSTGRES_PORT=5432
```

Redis / Celery:

```text
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
```

External API:

```text
OPENAI_API_KEY
ELEVENLABS_API_KEY
ELEVEN_VOICE_EMMA
ELEVEN_VOICE_DAVID
YOUTUBE_CLIENT_SECRET_FILE
YOUTUBE_TOKEN_FILE
```

Storage / MinIO:

```text
STORAGE_BACKEND=s3
S3_ENDPOINT_URL=http://minio:9000
S3_ACCESS_KEY_ID
S3_SECRET_ACCESS_KEY
S3_BUCKET_NAME=content-factory
S3_REGION_NAME=us-east-1
S3_USE_SSL=false
```

Media paths:

```text
MEDIA_WORKDIR=/tmp/content-factory
MEDIA_ASSETS_ROOT=/app/assets/media
MEDIA_BACKGROUND_VIDEO_PATH=/app/assets/media/backgrounds/default-background.mp4
MEDIA_INTRO_VIDEO_PATH=/app/assets/media/backgrounds/intro-silent.mp4
MEDIA_INTRO_MUSIC_PATH=/app/assets/media/music/intro.mp3
MEDIA_OUTRO_MUSIC_PATH=/app/assets/media/music/outro.mp3
MEDIA_BACKGROUND_MUSIC_PATH=/app/assets/media/music/background.mp3
```

Before SSL is configured, these values may temporarily be false/0 for initial HTTP smoke tests:

```env
SECURE_SSL_REDIRECT=false
SESSION_COOKIE_SECURE=false
CSRF_COOKIE_SECURE=false
SECURE_HSTS_SECONDS=0
```

After HTTPS is ready, update them:

```env
SECURE_SSL_REDIRECT=true
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
SECURE_HSTS_SECONDS=3600
SECURE_HSTS_INCLUDE_SUBDOMAINS=false
SECURE_HSTS_PRELOAD=false
```

Do not enable HSTS preload during the first deployment.

## Production Secret Safety

The following files must not be committed with real values:

```text
.env
.env.prod
config/youtube/client_secret.json
config/youtube/token.json
credentials.json
token.json
```

Restrict `.env.prod` permissions:

```bash
chmod 600 .env.prod
```

## Create Backup Directories

```bash
sudo mkdir -p /var/backups/content-factory/postgres
sudo mkdir -p /var/backups/content-factory/minio
sudo mkdir -p /var/backups/content-factory/files
sudo chown -R deploy:deploy /var/backups/content-factory
```

Note:

```text
MEDIA_WORKDIR is not a backup target.
outputs/ is not a backup target.
Generated media is stored in MinIO.
```

## YouTube OAuth Files

Create YouTube config directory if needed:

```bash
mkdir -p /opt/content-factory/config/youtube
```

Production paths must match `.env.prod`:

```env
YOUTUBE_CLIENT_SECRET_FILE=/app/config/youtube/client_secret.json
YOUTUBE_TOKEN_FILE=/app/config/youtube/token.json
```

Never commit:

```text
config/youtube/client_secret.json
config/youtube/token.json
```

## Docker Volume Check

If PostgreSQL volume is external, create it before first deploy:

```bash
docker volume create content_factory_postgres_data
```

MinIO volume is created by Compose. Check:

```bash
docker volume ls | grep content
docker volume ls | grep minio
```

## First Production-Like Deploy

From project directory:

```bash
cd /opt/content-factory
make prod-config
make prod-up-d
```

Check containers:

```bash
make prod-ps
```

or:

```bash
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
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

## Smoke Tests

```bash
make prod-health
make prod-nginx-test
make prod-check
make prod-storage-smoke
```

Expected:

```text
/nginx-health -> 200
/api/health/ -> 200
nginx -t -> successful
storage_smoke_test -> passed
```

During local HTTP or initial HTTP smoke tests, Django `check --deploy` may show some HTTPS warnings.

These can be intentionally accepted before HTTPS is configured:

```text
SECURE_SSL_REDIRECT=false
SESSION_COOKIE_SECURE=false
CSRF_COOKIE_SECURE=false
SECURE_HSTS_SECONDS=0
```

After real HTTPS, update these settings.

## Create Superuser

```bash
make prod-createsuperuser
```

Alternative:

```bash
make prod-shell
```

Then use Django shell/management commands.

## Test Users

Editor/viewer users may be created for first smoke tests.

Recommended roles:

```text
admin
editor
viewer
```

Check:

```text
admin can download all media
editor can download own content media
viewer cannot generate
non-owner download returns 403
```

## Domain and DNS

Create DNS A records:

```text
example.com -> YOUR_SERVER_IP
www.example.com -> YOUR_SERVER_IP
```

Then update `.env.prod`:

```env
ALLOWED_HOSTS=example.com,www.example.com
CSRF_TRUSTED_ORIGINS=https://example.com,https://www.example.com
CORS_ALLOWED_ORIGINS=https://example.com,https://www.example.com
```

Nginx `server_name` should be updated with the real domain:

```nginx
server_name example.com www.example.com;
```

## SSL / HTTPS

Certbot or another SSL strategy can be used.

After HTTPS works, update `.env.prod`:

```env
SECURE_SSL_REDIRECT=true
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
SECURE_HSTS_SECONDS=3600
SECURE_HSTS_INCLUDE_SUBDOMAINS=false
SECURE_HSTS_PRELOAD=false
```

Restart:

```bash
make prod-down
make prod-up-d
```

Re-check:

```bash
make prod-health
make prod-check
```

## MinIO Console Access

MinIO console must not be public.

SSH tunnel:

```bash
ssh -L 9001:localhost:9001 deploy@YOUR_SERVER_IP
```

Local browser:

```text
http://localhost:9001
```

Credentials:

```text
S3_ACCESS_KEY_ID
S3_SECRET_ACCESS_KEY
```

Bucket:

```text
content-factory
```

## Basic Maintenance Commands

Pull latest code:

```bash
cd /opt/content-factory
git pull
```

Restart production stack:

```bash
make prod-up-d
```

Follow logs:

```bash
make prod-logs
```

Health check:

```bash
make prod-health
```

Storage smoke:

```bash
make prod-storage-smoke
```

## Final VPS Checklist

```text
[ ] deploy user created
[ ] SSH key login works
[ ] root login disabled
[ ] password login disabled
[ ] UFW enabled
[ ] SSH allowed
[ ] HTTP allowed
[ ] HTTPS allowed
[ ] 9000/9001 not public
[ ] Docker installed
[ ] docker compose works
[ ] deploy user can run Docker
[ ] repository cloned under /opt/content-factory
[ ] .env.prod created
[ ] .env.prod chmod 600
[ ] PostgreSQL external volume created
[ ] backup directories created
[ ] prod stack starts
[ ] /nginx-health returns 200
[ ] /api/health/ returns 200
[ ] storage_smoke_test passes
[ ] admin created
[ ] login works
[ ] generated media download works
[ ] short media download works
[ ] cron backup configured or planned as first post-deploy task
```