Docker kurulumu için official Docker apt repository yaklaşımını baz alıyoruz; Docker dokümanı Ubuntu’da ilk kurulum için Docker apt repository kurulmasını öneriyor. ([Docker Documentation][1]) UFW tarafında da kritik kural: firewall enable etmeden önce SSH/OpenSSH izin verilmezse VPS’e erişimi kilitleme riski var. ([DigitalOcean][2])

---

# `docs/en/vps-setup.md`

````markdown
# Content Factory VPS Setup Guide

This document describes the initial VPS setup process for deploying Content Factory on a single Ubuntu server.

The goal is a secure, practical, solo-developer-friendly VPS setup.

## Target Architecture

Initial deployment target:

```text
Ubuntu VPS
Docker Engine
Docker Compose
Nginx container
Django/Gunicorn web container
Celery workers
PostgreSQL container
Redis container
````

This setup intentionally avoids Kubernetes and managed cloud complexity at the first stage.

## Recommended VPS Size

Minimum usable:

```text
2 vCPU
4 GB RAM
80 GB SSD
```

Recommended comfortable start:

```text
4 vCPU
8 GB RAM
160 GB SSD
```

Why:

* FFmpeg rendering can consume CPU heavily.
* Celery workers run in parallel.
* PostgreSQL, Redis, Django, Nginx and multiple workers share the same machine.
* Generated media files can grow quickly.

## Initial Server Login

Connect as root or the provider-created user:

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

On your local machine, copy your SSH key:

```bash
ssh-copy-id deploy@YOUR_SERVER_IP
```

Then test:

```bash
ssh deploy@YOUR_SERVER_IP
```

Do not disable password login until SSH key login is confirmed.

## SSH Hardening

Edit SSH config:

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

Keep your current SSH session open and test from a new terminal:

```bash
ssh deploy@YOUR_SERVER_IP
```

If the new login works, continue.

## Firewall Setup

Before enabling UFW, allow SSH:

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

## Install Docker Engine

Use Docker Engine, not Docker Desktop, on the VPS.

Set up Docker's apt repository and install Docker packages following the official Docker Engine Ubuntu installation flow.

Typical package list:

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

Allow deploy user to run Docker:

```bash
sudo usermod -aG docker deploy
```

Log out and log back in:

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

Clone repository:

```bash
cd /opt/content-factory
git clone <repo-url> .
```

## Create Production Environment File

```bash
cp .env.prod.example .env.prod
nano .env.prod
```

Required values:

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

Before SSL is configured, these may temporarily be false:

```env
SECURE_SSL_REDIRECT=false
SESSION_COOKIE_SECURE=false
CSRF_COOKIE_SECURE=false
```

After HTTPS is ready, set them to true.

## Create Backup Directories

```bash
sudo mkdir -p /var/backups/content-factory/postgres
sudo mkdir -p /var/backups/content-factory/files
sudo chown -R deploy:deploy /var/backups/content-factory
```

## YouTube OAuth Files

Create YouTube config directory if needed:

```bash
mkdir -p /opt/content-factory/config/youtube
```

Production paths should match `.env.prod`:

```env
YOUTUBE_CLIENT_SECRET_FILE=/app/config/youtube/client_secret.json
YOUTUBE_TOKEN_FILE=/app/config/youtube/token.json
```

Never commit:

```text
config/youtube/client_secret.json
config/youtube/token.json
```

## First Deploy

From project directory:

```bash
cd /opt/content-factory
make prod-up
```

Check containers:

```bash
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

Run Django check:

```bash
make prod-check
```

Run smoke tests:

```bash
curl -i http://localhost/nginx-health
curl -i http://localhost/api/health/
curl -i http://localhost/admin/
```

## Create Superuser

```bash
make prod-shell
```

Then in Django shell or use management command:

```bash
docker compose <compose-files> --env-file .env.prod exec web python manage.py createsuperuser
```

If the project Makefile later includes a helper, prefer that.

## Domain and DNS

Create DNS A record:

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

Update Nginx `server_name` when moving from smoke test to real domain:

```nginx
server_name example.com www.example.com;
```

## SSL / HTTPS

Use Certbot or another SSL strategy.

After HTTPS works, update `.env.prod`:

```env
SECURE_SSL_REDIRECT=true
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
```

Restart:

```bash
make prod-down
make prod-up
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

## Basic Maintenance Commands

Pull latest code:

```bash
cd /opt/content-factory
git pull
```

Restart production stack:

```bash
make prod-up
```

View logs:

```bash
make prod-logs
```

Check health:

```bash
curl -i http://localhost/api/health/
```

Run backup manually:

```bash
PROJECT_DIR=/opt/content-factory \
ENV_FILE=.env.prod \
POSTGRES_BACKUP_DIR=/var/backups/content-factory/postgres \
FILES_BACKUP_DIR=/var/backups/content-factory/files \
RETENTION_DAYS=14 \
./deploy/scripts/backup_all.sh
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
[ ] Docker installed
[ ] docker compose works
[ ] deploy user can run docker
[ ] repository cloned under /opt/content-factory
[ ] .env.prod created
[ ] backup directories created
[ ] prod stack starts
[ ] /nginx-health returns 200
[ ] /api/health/ returns 200
[ ] admin opens
[ ] login works
[ ] cron backup configured
```

````

