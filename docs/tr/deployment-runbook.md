# Content Factory Deployment Runbook

Bu doküman Content Factory projesinin manuel deploy ve operasyon akışını açıklar.

Mevcut hedef ortam:

```text
Docker Compose kullanan tek bir Ubuntu VPS
```

Server hazırlığı için bak:

```text
docs/tr/vps-setup.md
```

## Deployment Yaklaşımı

Content Factory, production benzeri ama maliyet odaklı bir Docker Compose stack’i olarak deploy edilir.

Bu aşamada Kubernetes veya gereksiz bulut karmaşıklığı bilinçli olarak tercih edilmez.

Ana hedefler:

- Solo developer için güvenli deploy
- Net rollback akışı
- Riskli değişikliklerden önce açık backup adımı
- Docker Compose tabanlı runtime
- Web ve worker process’lerinin ayrılması
- Generated media için MinIO/S3-compatible storage kullanımı
- Overengineering yapmadan production-grade alışkanlıklar

## Runtime Servisleri

Production Compose stack şu servislerden oluşur:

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

Worker queue eşleşmesi:

```text
default -> orchestration ve hafif tasklar
llm     -> LLM/script/metadata generation
audio   -> TTS/audio generation
video   -> subtitle/video rendering
```

Storage:

```text
minio      -> S3-compatible object storage
minio-init -> bucket bootstrap
```

## Compose Profili

Production-like runtime şu Compose zinciriyle çalışır:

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

Makefile helper:

```bash
make prod-config
make prod-up-d
make prod-down
make prod-ps
make prod-logs
make prod-smoke
```

## Gerekli Dosyalar

Production için gerekli dosyalar:

```text
.env.prod
docker/compose/*.yml
deploy/nginx/default.conf
deploy/scripts/*.sh
assets/media/*
```

Gerçek production secret’ları asla commitlenmemelidir.

Gerekli secret/config değerleri:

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

## İlk VPS Kurulumu

Eğer VPS henüz hazırlanmadıysa önce çalıştır:

```text
docs/tr/vps-setup.md
```

Özet:

```bash
sudo mkdir -p /opt/content-factory
sudo chown -R deploy:deploy /opt/content-factory

cd /opt/content-factory
git clone <repo-url> .
cp .env.prod.example .env.prod
nano .env.prod
```

PostgreSQL external volume gerekiyorsa:

```bash
docker volume create content_factory_postgres_data
```

Backup dizinleri:

```bash
sudo mkdir -p /var/backups/content-factory/postgres
sudo mkdir -p /var/backups/content-factory/minio
sudo mkdir -p /var/backups/content-factory/files
sudo chown -R deploy:deploy /var/backups/content-factory
```

## Production Env

`.env.prod` içinde temel değerler:

```text
DJANGO_SETTINGS_MODULE=config.settings.prod
DEBUG=false
SECRET_KEY
ALLOWED_HOSTS
CSRF_TRUSTED_ORIGINS
CORS_ALLOWED_ORIGINS
```

VPS içindeki MinIO için:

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

HTTP smoke test sırasında geçici olarak:

```env
SECURE_SSL_REDIRECT=false
SESSION_COOKIE_SECURE=false
CSRF_COOKIE_SECURE=false
SECURE_HSTS_SECONDS=0
```

HTTPS sonrası:

```env
SECURE_SSL_REDIRECT=true
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
SECURE_HSTS_SECONDS=3600
SECURE_HSTS_INCLUDE_SUBDOMAINS=false
SECURE_HSTS_PRELOAD=false
```

## Deploy

### 1. Son kodu çek

```bash
cd /opt/content-factory
git pull
```

### 2. Compose config kontrolü

```bash
make prod-config
```

Şunları doğrula:

```text
web -> config.settings.prod
celery-* -> config.settings.prod
minio service var
minio-init service var
nginx service var
STORAGE_BACKEND=s3
S3_ENDPOINT_URL=http://minio:9000
```

### 3. Servisleri build et ve başlat

```bash
make prod-up-d
```

### 4. Servis durumunu kontrol et

```bash
make prod-ps
```

Beklenen:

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

### 5. Migration ve static dosyalar

Mevcut MVP production command içinde web startup sırasında şu adımlar çalışır:

```text
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn config.wsgi:application
```

Bu yüzden normal deploy’da ayrıca çalıştırmak zorunlu değildir.

Yine de manuel çalıştırmak gerekirse:

```bash
make prod-migrate
make prod-collectstatic
```

## Smoke Testleri

Tek komut:

```bash
make prod-smoke
```

Ayrı ayrı:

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

Beklenen:

```text
HTTP/1.1 200 OK
```

### App health

```bash
curl -i http://localhost/api/health/
```

Beklenen:

```json
{
  "status": "ok"
}
```

### Nginx config

```bash
make prod-nginx-test
```

Beklenen:

```text
nginx: configuration file /etc/nginx/nginx.conf test is successful
```

### Django deploy check

```bash
make prod-check
```

HTTP smoke test sırasında bazı HTTPS uyarıları görülebilir.

HTTPS kurulmadan önce şu uyarılar bilinçli olarak kabul edilebilir:

```text
SECURE_SSL_REDIRECT=false
SESSION_COOKIE_SECURE=false
CSRF_COOKIE_SECURE=false
SECURE_HSTS_SECONDS=0
```

Gerçek HTTPS sonrası bu ayarlar açılmalıdır.

### Storage smoke test

```bash
make prod-storage-smoke
```

Beklenen:

```text
Storage smoke test passed.
```

Bu test şunları doğrular:

```text
upload
exists
get_url
presigned URL generation
download
downloaded content validation
```

## Admin ve Test Kullanıcıları

Superuser oluştur:

```bash
make prod-createsuperuser
```

Editor/viewer test kullanıcıları oluşturulabilir.

Test edilecek roller:

```text
admin
editor
viewer
```

Kurallar:

```text
admin -> tüm generated media dosyalarını indirebilir
editor -> kendi content media dosyalarını indirebilir
viewer -> generation yapamamalı
non-owner -> başka kullanıcının media dosyasını indirememeli
```

## API Smoke Test

Role-based API smoke script kullanılabilir:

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

Beklenen:

```text
login başarılı
health endpointleri başarılı
content endpointleri başarılı
download endpointleri role göre 200/403/404 dönüyor
summary failed=0
```

## Generated Media Flow

Generated media artık `/outputs` altında public tutulmaz.

Kalıcı generated media MinIO/S3-compatible storage içinde saklanır.

Temporary dosyalar:

```text
MEDIA_WORKDIR=/tmp/content-factory
```

Storage key örnekleri:

```text
contents/{content_id}/audio/audio.mp3
contents/{content_id}/subtitles/subtitle.ass
contents/{content_id}/videos/video.mp4

shorts/{short_id}/audio/audio.mp3
shorts/{short_id}/videos/video.mp4
```

Download endpointleri:

```text
GET /api/contents/{content_id}/download/audio/
GET /api/contents/{content_id}/download/subtitle/
GET /api/contents/{content_id}/download/video/

GET /api/shorts/{short_id}/download/audio/
GET /api/shorts/{short_id}/download/video/
```

Frontend `audio_path`, `subtitle_path`, `video_path` alanlarını public URL gibi kullanmamalıdır.

Bu alanlar storage key olarak düşünülmelidir.

## MinIO Operasyonu

MinIO public açılmamalıdır.

Önerilen port binding:

```text
127.0.0.1:9000:9000
127.0.0.1:9001:9001
```

Console erişimi:

```bash
ssh -L 9001:localhost:9001 deploy@YOUR_SERVER_IP
```

Sonra local browser:

```text
http://localhost:9001
```

Bucket:

```text
content-factory
```

Bucket private kalmalıdır.

Frontend doğrudan MinIO URL kullanmamalıdır.

## Deploy Öncesi Backup

Riskli deploy’lardan önce backup alınmalıdır.

Minimum backup hedefleri:

```text
PostgreSQL database
MinIO data
.env.prod güvenli manuel kopya
assets/media server-specific override varsa
```

Backup dizinleri:

```text
/var/backups/content-factory/postgres
/var/backups/content-factory/minio
/var/backups/content-factory/files
```

`MEDIA_WORKDIR` backup hedefi değildir.

`outputs/` backup hedefi değildir.

## PostgreSQL Backup

Örnek manuel backup:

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

Eğer backup scriptleri varsa onlar tercih edilmelidir.

## MinIO Backup

İlk MVP için seçenekler:

```text
Docker volume backup
mc mirror
provider-level snapshot
```

MinIO aynı VPS diskinde olduğu için VPS disk kaybı durumunda hem app hem media kaybolabilir.

Bu nedenle ciddi production aşamasında managed object storage önerilir.

İlk aşama için MinIO kabul edilebilir ama backup planı unutulmamalıdır.

## Cron Backup

Crontab’i aç:

```bash
crontab -e
```

Her gece 00:00’da günlük backup örneği:

```cron
0 0 * * * PROJECT_DIR=/opt/content-factory ENV_FILE=.env.prod POSTGRES_BACKUP_DIR=/var/backups/content-factory/postgres FILES_BACKUP_DIR=/var/backups/content-factory/files RETENTION_DAYS=14 /opt/content-factory/deploy/scripts/backup_all.sh >> /var/log/content-factory-backup.log 2>&1
```

Backup scriptleri güncel storage mimarisiyle uyumlu olmalıdır.

Generated media için `outputs/` değil, MinIO backup alınmalıdır.

## PostgreSQL Restore

Sadece gerektiğinde kullanılmalıdır.

Örnek:

```bash
PROJECT_DIR=/opt/content-factory \
ENV_FILE=.env.prod \
./deploy/scripts/restore_postgres.sh /var/backups/content-factory/postgres/<backup-file>.dump.gz
```

Restore destructive olabilir.

Restore öncesi mevcut DB ayrıca yedeklenmelidir.

## Rollback

### 1. Önceki çalışan commit’i bul

```bash
git log --oneline -10
```

### 2. Önceki commit’e dön

```bash
git checkout <commit-hash>
```

### 3. Stack’i yeniden başlat

```bash
make prod-up-d
```

### 4. Smoke testleri çalıştır

```bash
make prod-smoke
```

### 5. Database rollback uyarısı

Başarısız deploy destructive migration çalıştırdıysa sadece kod rollback yeterli olmayabilir.

Sadece gerekiyorsa PostgreSQL restore kullan.

## Production HTTPS Checklist

Domain ve SSL yapılandırıldıktan sonra:

```env
SECURE_SSL_REDIRECT=true
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
SECURE_HSTS_SECONDS=3600
SECURE_HSTS_INCLUDE_SUBDOMAINS=false
SECURE_HSTS_PRELOAD=false
```

Şunları güncelle:

```env
ALLOWED_HOSTS=example.com,www.example.com
CSRF_TRUSTED_ORIGINS=https://example.com,https://www.example.com
CORS_ALLOWED_ORIGINS=https://example.com,https://www.example.com
```

Sonra yeniden başlat:

```bash
make prod-down
make prod-up-d
```

Kontrol:

```bash
make prod-health
make prod-check
```

## Operasyon Notları

### Nginx health

Nginx container healthcheck’i Nginx process/config durumunu doğrulamalıdır.

Endpoint:

```text
/nginx-health
```

### Web health

Web healthcheck şu endpoint’i kullanır:

```text
/api/health/
```

Bu endpoint şunları doğrular:

- Django çalışıyor
- Database erişilebilir
- Redis erişilebilir

### Generated media

Generated media için doğru akış:

```text
FFmpeg/TTS/subtitle temp file -> MEDIA_WORKDIR
upload -> GeneratedMediaStorageService
permanent object -> MinIO
download -> backend permission endpoint
```

Yanlış akış:

```text
public /outputs serving
frontend direct file path usage
direct MinIO public bucket access
```

## Manuel Post-Deploy Checklist

Her deploy sonrası kontrol et:

```text
[ ] make prod-ps healthy container gösteriyor
[ ] /nginx-health 200 dönüyor
[ ] /api/health/ 200 dönüyor
[ ] make prod-nginx-test başarılı
[ ] make prod-storage-smoke başarılı
[ ] admin sayfası açılıyor
[ ] login çalışıyor
[ ] /api/auth/me/ çalışıyor
[ ] content list çalışıyor
[ ] manual content oluşturuluyor
[ ] pipeline audio/subtitle/video üretiyor
[ ] generated media download çalışıyor
[ ] short generation çalışıyor
[ ] short media download çalışıyor
[ ] Celery workerlar çalışıyor
[ ] Redis erişilebilir
[ ] PostgreSQL erişilebilir
[ ] MinIO erişilebilir
[ ] Static dosyalar yükleniyor
[ ] Loglarda kritik hata yok
```

Loglar:

```bash
make prod-logs
```

Spesifik servisler:

```bash
make prod-logs-web
make prod-logs-nginx
make prod-logs-minio
make prod-logs-default
make prod-logs-llm
make prod-logs-audio
make prod-logs-video
```

## İlk Deploy Sonrasına Bırakılabilecekler

Aşağıdakiler önemlidir fakat ilk çalışan deploy sonrasına bırakılabilir:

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