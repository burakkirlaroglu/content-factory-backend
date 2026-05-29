# Content Factory VPS Kurulum Rehberi

Bu doküman Content Factory projesini tek bir Ubuntu VPS üzerinde çalıştırmak için ilk server setup sürecini açıklar.

Amaç güvenli, pratik ve solo developer dostu bir VPS kurulumu yapmaktır.

Bu doküman server hazırlığına odaklanır:

```text
SSH
firewall
Docker Engine
deploy user
proje dizini
repository clone
.env.prod hazırlığı
ilk prod-like stack kontrolü
```

Uygulama deploy, rollback, smoke test ve bakım akışı için ayrıca bak:

```text
docs/tr/deployment-runbook.md
```

## Hedef Mimari

İlk deployment hedefi:

```text
Ubuntu VPS
Docker Engine
Docker Compose
Nginx container
Django/Gunicorn web container
Celery worker containerları
PostgreSQL container
Redis container
MinIO container
MinIO bucket bootstrap container
```

Bu aşamada Kubernetes veya managed cloud karmaşıklığı bilinçli olarak tercih edilmez.

İlk hedef:

```text
tek VPS
tek repo
Docker Compose
private MinIO bucket
backend permission kontrollü download endpointleri
```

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

- FFmpeg render CPU tüketir.
- Celery workerlar paralel çalışır.
- PostgreSQL, Redis, Django, Nginx, MinIO ve workerlar aynı makinede çalışır.
- Generated media dosyaları MinIO içinde VPS diskinde büyür.
- İlk aşamada kullanıcı/trafik az olsa da render işlemleri kaynak tüketir.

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

Mevcut SSH oturumunu kapatma.

Yeni terminalden test et:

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

MinIO portları public açılmamalıdır.

Aşağıdaki portlar internetten erişilebilir olmamalıdır:

```text
9000
9001
5432
6379
8000
```

MinIO console erişimi gerektiğinde SSH tunnel kullanılmalıdır:

```bash
ssh -L 9001:localhost:9001 deploy@YOUR_SERVER_IP
```

Sonra local browser’dan aç:

```text
http://localhost:9001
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

Gerekli temel değerler:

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

SSL kurulmadan önce ilk HTTP smoke test için şu değerler geçici olarak false/0 olabilir:

```env
SECURE_SSL_REDIRECT=false
SESSION_COOKIE_SECURE=false
CSRF_COOKIE_SECURE=false
SECURE_HSTS_SECONDS=0
```

HTTPS hazır olduktan sonra değiştirilecek değerler:

```env
SECURE_SSL_REDIRECT=true
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
SECURE_HSTS_SECONDS=3600
SECURE_HSTS_INCLUDE_SUBDOMAINS=false
SECURE_HSTS_PRELOAD=false
```

İlk deploy’da HSTS preload açılmamalıdır.

## Production Secret Güvenliği

Aşağıdaki dosyalar gerçek değerlerle commitlenmemelidir:

```text
.env
.env.prod
config/youtube/client_secret.json
config/youtube/token.json
credentials.json
token.json
```

`.env.prod` dosyasının izinlerini sıkılaştır:

```bash
chmod 600 .env.prod
```

## Backup Dizinlerini Oluştur

```bash
sudo mkdir -p /var/backups/content-factory/postgres
sudo mkdir -p /var/backups/content-factory/minio
sudo mkdir -p /var/backups/content-factory/files
sudo chown -R deploy:deploy /var/backups/content-factory
```

Not:

```text
MEDIA_WORKDIR backup hedefi değildir.
outputs/ backup hedefi değildir.
Generated media MinIO içinde tutulur.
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

## Docker Volume Kontrolü

Projede PostgreSQL volume external ise ilk deploy öncesi oluştur:

```bash
docker volume create content_factory_postgres_data
```

MinIO volume compose tarafından oluşturulur. Kontrol:

```bash
docker volume ls | grep content
docker volume ls | grep minio
```

## İlk Production-Like Deploy

Proje dizininden:

```bash
cd /opt/content-factory
make prod-config
make prod-up-d
```

Container durumunu kontrol et:

```bash
make prod-ps
```

veya:

```bash
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

Beklenen servisler:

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

## Smoke Testleri

```bash
make prod-health
make prod-nginx-test
make prod-check
make prod-storage-smoke
```

Beklenen:

```text
/nginx-health -> 200
/api/health/ -> 200
nginx -t -> successful
storage_smoke_test -> passed
```

Local HTTP veya ilk HTTP smoke test sırasında Django `check --deploy` bazı HTTPS uyarıları verebilir.

Bunlar HTTPS kurulmadan önce bilinçli olarak kabul edilebilir:

```text
SECURE_SSL_REDIRECT=false
SESSION_COOKIE_SECURE=false
CSRF_COOKIE_SECURE=false
SECURE_HSTS_SECONDS=0
```

Gerçek HTTPS sonrası bu ayarlar güncellenmelidir.

## Superuser Oluştur

```bash
make prod-createsuperuser
```

Alternatif:

```bash
make prod-shell
```

Sonra Django shell/management komutları kullanılabilir.

## Test Kullanıcıları

İlk smoke test için admin dışında editor/viewer kullanıcıları oluşturulabilir.

Önerilen roller:

```text
admin
editor
viewer
```

Kontrol edilecekler:

```text
admin tüm media dosyalarını indirebilmeli
editor kendi content media dosyalarını indirebilmeli
viewer generation yapamamalı
non-owner download 403 dönmeli
```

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

Nginx `server_name` gerçek domain ile güncellenmelidir:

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
SECURE_HSTS_SECONDS=3600
SECURE_HSTS_INCLUDE_SUBDOMAINS=false
SECURE_HSTS_PRELOAD=false
```

Yeniden başlat:

```bash
make prod-down
make prod-up-d
```

Tekrar kontrol:

```bash
make prod-health
make prod-check
```

## MinIO Console Erişimi

MinIO console public açılmamalıdır.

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

## Temel Bakım Komutları

Son kodu çek:

```bash
cd /opt/content-factory
git pull
```

Production stack’i yeniden başlat:

```bash
make prod-up-d
```

Logları izle:

```bash
make prod-logs
```

Health kontrol:

```bash
make prod-health
```

Storage smoke:

```bash
make prod-storage-smoke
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
[ ] 9000/9001 public açık değil
[ ] Docker kuruldu
[ ] docker compose çalışıyor
[ ] deploy user docker çalıştırabiliyor
[ ] repository /opt/content-factory altında klonlandı
[ ] .env.prod oluşturuldu
[ ] .env.prod chmod 600
[ ] PostgreSQL external volume oluşturuldu
[ ] backup dizinleri oluşturuldu
[ ] prod stack başlıyor
[ ] /nginx-health 200 dönüyor
[ ] /api/health/ 200 dönüyor
[ ] storage_smoke_test geçiyor
[ ] admin oluşturuldu
[ ] login çalışıyor
[ ] generated media download çalışıyor
[ ] short media download çalışıyor
[ ] cron backup ayarlandı veya deploy sonrası ilk iş olarak planlandı
```