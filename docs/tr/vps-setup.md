# `docs/tr/vps-setup.md`

```markdown
# Content Factory VPS Kurulum Rehberi

Bu doküman Content Factory projesini tek bir Ubuntu VPS üzerinde çalıştırmak için ilk server setup sürecini açıklar.

Amaç güvenli, pratik ve solo developer dostu bir VPS kurulumu yapmaktır.

## Hedef Mimari

İlk deployment hedefi:

```text
Ubuntu VPS
Docker Engine
Docker Compose
Nginx container
Django/Gunicorn web container
Celery workerlar
PostgreSQL container
Redis container
````

Bu aşamada Kubernetes veya managed cloud karmaşıklığı bilinçli olarak tercih edilmez.

## Önerilen VPS Boyutu

Minimum kullanılabilir:

```text
2 vCPU
4 GB RAM
80 GB SSD
```

Daha rahat başlangıç:

```text
4 vCPU
8 GB RAM
160 GB SSD
```

Neden:

* FFmpeg render CPU tüketir.
* Celery workerlar paralel çalışır.
* PostgreSQL, Redis, Django, Nginx ve workerlar aynı makinede çalışır.
* Generated media dosyaları hızlı büyüyebilir.

## İlk Server Girişi

Root veya provider’ın verdiği kullanıcı ile bağlan:

```bash
ssh root@YOUR_SERVER_IP
```

Sistem paketlerini güncelle:

```bash
sudo apt update
sudo apt upgrade -y
```

Temel araçları kur:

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

## Deploy Kullanıcısı Oluştur

Dedicated deploy user oluştur:

```bash
sudo adduser deploy
sudo usermod -aG sudo deploy
```

Deploy kullanıcısına geç:

```bash
su - deploy
```

## SSH Key Kurulumu

Local makineden SSH key’i VPS’e kopyala:

```bash
ssh-copy-id deploy@YOUR_SERVER_IP
```

Sonra test et:

```bash
ssh deploy@YOUR_SERVER_IP
```

SSH key login çalıştığından emin olmadan password login’i kapatma.

## SSH Hardening

SSH config’i aç:

```bash
sudo nano /etc/ssh/sshd_config
```

Önerilen ayarlar:

```text
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
```

SSH servisini restart et:

```bash
sudo systemctl restart ssh
```

Mevcut SSH oturumunu kapatma. Yeni terminalden test et:

```bash
ssh deploy@YOUR_SERVER_IP
```

Yeni login çalışıyorsa devam et.

## Firewall Kurulumu

UFW enable etmeden önce SSH’e izin ver:

```bash
sudo ufw allow OpenSSH
```

HTTP ve HTTPS için izin ver:

```bash
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
```

UFW’yi aktif et:

```bash
sudo ufw enable
```

Durumu kontrol et:

```bash
sudo ufw status verbose
```

Beklenen açık portlar:

```text
22/tcp veya OpenSSH
80/tcp
443/tcp
```

## Docker Engine Kurulumu

VPS üzerinde Docker Desktop değil, Docker Engine kullanılmalıdır.

Docker’ın official apt repository akışıyla Docker Engine kurulmalıdır.

Tipik başlangıç paketleri:

```bash
sudo apt update
sudo apt install -y ca-certificates curl
```

Keyrings dizinini oluştur:

```bash
sudo install -m 0755 -d /etc/apt/keyrings
```

Docker GPG key ekle:

```bash
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
  -o /etc/apt/keyrings/docker.asc

sudo chmod a+r /etc/apt/keyrings/docker.asc
```

Docker repository ekle:

```bash
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
```

Docker kur:

```bash
sudo apt update

sudo apt install -y \
  docker-ce \
  docker-ce-cli \
  containerd.io \
  docker-buildx-plugin \
  docker-compose-plugin
```

Doğrula:

```bash
docker --version
docker compose version
```

Deploy kullanıcısını Docker grubuna ekle:

```bash
sudo usermod -aG docker deploy
```

Çıkış yapıp tekrar gir:

```bash
exit
ssh deploy@YOUR_SERVER_IP
```

Docker test:

```bash
docker run hello-world
```

## Proje Dizini Oluştur

```bash
sudo mkdir -p /opt/content-factory
sudo chown -R deploy:deploy /opt/content-factory
```

Repository’yi klonla:

```bash
cd /opt/content-factory
git clone <repo-url> .
```

## Production Env Dosyası Oluştur

```bash
cp .env.prod.example .env.prod
nano .env.prod
```

Gerekli değerler:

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

SSL kurulmadan önce şu değerler geçici olarak false olabilir:

```env
SECURE_SSL_REDIRECT=false
SESSION_COOKIE_SECURE=false
CSRF_COOKIE_SECURE=false
```

HTTPS hazır olduktan sonra true yapılmalıdır.

## Backup Dizinlerini Oluştur

```bash
sudo mkdir -p /var/backups/content-factory/postgres
sudo mkdir -p /var/backups/content-factory/files
sudo chown -R deploy:deploy /var/backups/content-factory
```

## YouTube OAuth Dosyaları

Gerekirse YouTube config dizinini oluştur:

```bash
mkdir -p /opt/content-factory/config/youtube
```

Production path değerleri `.env.prod` ile uyumlu olmalı:

```env
YOUTUBE_CLIENT_SECRET_FILE=/app/config/youtube/client_secret.json
YOUTUBE_TOKEN_FILE=/app/config/youtube/token.json
```

Asla commitlenmemesi gerekenler:

```text
config/youtube/client_secret.json
config/youtube/token.json
```

## İlk Deploy

Proje dizininden:

```bash
cd /opt/content-factory
make prod-up
```

Container durumunu kontrol et:

```bash
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

Django check çalıştır:

```bash
make prod-check
```

Smoke testleri çalıştır:

```bash
curl -i http://localhost/nginx-health
curl -i http://localhost/api/health/
curl -i http://localhost/admin/
```

## Superuser Oluştur

```bash
make prod-shell
```

Django shell veya management command ile:

```bash
docker compose <compose-files> --env-file .env.prod exec web python manage.py createsuperuser
```

İleride Makefile’a helper eklenirse onu tercih et.

## Domain ve DNS

DNS A record oluştur:

```text
example.com -> YOUR_SERVER_IP
www.example.com -> YOUR_SERVER_IP
```

Sonra `.env.prod` güncelle:

```env
ALLOWED_HOSTS=example.com,www.example.com
CSRF_TRUSTED_ORIGINS=https://example.com,https://www.example.com
CORS_ALLOWED_ORIGINS=https://example.com,https://www.example.com
```

Smoke testten gerçek domaine geçerken Nginx `server_name` güncelle:

```nginx
server_name example.com www.example.com;
```

## SSL / HTTPS

Certbot veya başka bir SSL stratejisi kullanılabilir.

HTTPS çalıştıktan sonra `.env.prod` güncelle:

```env
SECURE_SSL_REDIRECT=true
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
```

Yeniden başlat:

```bash
make prod-down
make prod-up
```

## Cron Backup

Crontab’i aç:

```bash
crontab -e
```

Her gece 00:00’da backup:

```cron
0 0 * * * PROJECT_DIR=/opt/content-factory ENV_FILE=.env.prod POSTGRES_BACKUP_DIR=/var/backups/content-factory/postgres FILES_BACKUP_DIR=/var/backups/content-factory/files RETENTION_DAYS=14 /opt/content-factory/deploy/scripts/backup_all.sh >> /var/log/content-factory-backup.log 2>&1
```

Logları kontrol et:

```bash
tail -f /var/log/content-factory-backup.log
```

## Temel Bakım Komutları

Son kodu çek:

```bash
cd /opt/content-factory
git pull
```

Production stack’i yeniden başlat:

```bash
make prod-up
```

Logları izle:

```bash
make prod-logs
```

Health kontrol:

```bash
curl -i http://localhost/api/health/
```

Manuel backup:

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
[ ] deploy user oluşturuldu
[ ] SSH key login çalışıyor
[ ] root login kapatıldı
[ ] password login kapatıldı
[ ] UFW aktif
[ ] SSH izni var
[ ] HTTP izni var
[ ] HTTPS izni var
[ ] Docker kuruldu
[ ] docker compose çalışıyor
[ ] deploy user docker çalıştırabiliyor
[ ] repository /opt/content-factory altında klonlandı
[ ] .env.prod oluşturuldu
[ ] backup dizinleri oluşturuldu
[ ] prod stack başlıyor
[ ] /nginx-health 200 dönüyor
[ ] /api/health/ 200 dönüyor
[ ] admin açılıyor
[ ] login çalışıyor
[ ] cron backup ayarlandı
```

````

Bu dokümanlar deployment runbook’u tamamlar: biri **VPS’i hazırlama**, diğeri **uygulamayı deploy etme/işletme** tarafını anlatıyor.

[1]: https://docs.docker.com/engine/install/ubuntu/?utm_source=chatgpt.com "Install Docker Engine on Ubuntu"
[2]: https://www.digitalocean.com/community/tutorials/ufw-essentials-common-firewall-rules-and-commands?utm_source=chatgpt.com "UFW Essentials: Common Firewall Rules and Commands ..."
