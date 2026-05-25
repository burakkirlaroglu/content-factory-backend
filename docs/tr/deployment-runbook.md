# `docs/tr/deployment-runbook.md`

```markdown
# Content Factory Deployment Runbook

Bu doküman Content Factory projesinin manuel deploy akışını açıklar.

Mevcut hedef ortam: Docker Compose kullanan tek bir Ubuntu VPS.

## Deployment Yaklaşımı

Content Factory, production benzeri ama maliyet odaklı bir Docker Compose stack’i olarak deploy edilir.

Bu aşamada Kubernetes veya gereksiz bulut karmaşıklığı bilinçli olarak tercih edilmez.

Ana hedefler:

- Solo developer için güvenli deploy
- Net rollback akışı
- Riskli değişikliklerden önce açık backup adımı
- Docker Compose tabanlı runtime
- Web ve worker process’lerinin ayrılması
- Overengineering yapmadan production-grade alışkanlıklar

## Runtime Servisleri

Production Compose stack şu servislerden oluşur:

- `nginx`
- `web`
- `celery-default`
- `celery-llm`
- `celery-audio`
- `celery-video`
- `db`
- `redis`

Worker queue eşleşmesi:

```text
default -> orchestration ve hafif tasklar
llm     -> LLM/script/metadata generation
audio   -> TTS/audio generation
video   -> subtitle/video rendering
````

## Gerekli Dosyalar

Production için gerekli dosyalar:

```text
.env.prod
docker/compose/*.yml
deploy/nginx/default.conf
deploy/scripts/*.sh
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
```

## İlk VPS Kurulumu

### 1. Deploy dizinini oluştur

```bash
sudo mkdir -p /opt/content-factory
sudo chown -R $USER:$USER /opt/content-factory
```

### 2. Repository’yi klonla

```bash
cd /opt/content-factory
git clone <repo-url> .
```

### 3. Production env dosyasını oluştur

```bash
cp .env.prod.example .env.prod
nano .env.prod
```

SSL kurulmadan önce ilk HTTP smoke test için aşağıdaki değerler geçici olarak false kalabilir:

```env
SECURE_SSL_REDIRECT=false
SESSION_COOKIE_SECURE=false
CSRF_COOKIE_SECURE=false
```

HTTPS yapılandırıldıktan sonra bu değerler true yapılmalıdır.

### 4. Backup dizinlerini oluştur

```bash
sudo mkdir -p /var/backups/content-factory/postgres
sudo mkdir -p /var/backups/content-factory/files
sudo chown -R $USER:$USER /var/backups/content-factory
```

## Deploy

### 1. Son kodu çek

```bash
cd /opt/content-factory
git pull
```

### 2. Servisleri build et ve başlat

```bash
make prod-up
```

### 3. Servis durumunu kontrol et

```bash
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

Beklenen:

```text
nginx -> healthy
web   -> healthy
db    -> healthy
redis -> healthy
```

### 4. Django check çalıştır

```bash
make prod-check
```

### 5. Migration çalıştır

Migration web container startup sırasında otomatik çalıştırılmaz.
Deploy sırasında bilinçli olarak ayrıca çalıştırılmalıdır.

```bash
make prod-migrate
```

### 6. Static dosyaları topla

Eğer collectstatic web startup komutu içinde yapılmıyorsa:

```bash
make prod-collectstatic
```

## Smoke Testleri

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

Beklenen:

```text
200, 302 veya admin login HTML’i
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

Beklenen:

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

## Deploy Öncesi Backup

Riskli deploy’lardan önce çalıştır:

```bash
PROJECT_DIR=/opt/content-factory \
ENV_FILE=.env.prod \
POSTGRES_BACKUP_DIR=/var/backups/content-factory/postgres \
FILES_BACKUP_DIR=/var/backups/content-factory/files \
RETENTION_DAYS=14 \
./deploy/scripts/backup_all.sh
```

Backup dosyaları şu dizinlerde oluşmalıdır:

```text
/var/backups/content-factory/postgres
/var/backups/content-factory/files
```

## PostgreSQL Restore

Sadece gerektiğinde kullanılmalıdır.

```bash
PROJECT_DIR=/opt/content-factory \
ENV_FILE=.env.prod \
./deploy/scripts/restore_postgres.sh /var/backups/content-factory/postgres/<backup-file>.dump.gz
```

Script onay ister:

```text
RESTORE
```

## Cron Backup

Crontab’i aç:

```bash
crontab -e
```

Her gece 00:00’da günlük backup:

```cron
0 0 * * * PROJECT_DIR=/opt/content-factory ENV_FILE=.env.prod POSTGRES_BACKUP_DIR=/var/backups/content-factory/postgres FILES_BACKUP_DIR=/var/backups/content-factory/files RETENTION_DAYS=14 /opt/content-factory/deploy/scripts/backup_all.sh >> /var/log/content-factory-backup.log 2>&1
```

Logları kontrol et:

```bash
tail -f /var/log/content-factory-backup.log
```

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
make prod-up
```

### 4. Smoke testleri çalıştır

```bash
curl -i http://localhost/api/health/
curl -i http://localhost/admin/
```

### 5. Database rollback uyarısı

Başarısız deploy destructive migration çalıştırdıysa sadece kod rollback yeterli olmayabilir.

Sadece gerekiyorsa PostgreSQL restore kullan:

```bash
./deploy/scripts/restore_postgres.sh <backup-file>.dump.gz
```

## Production HTTPS Checklist

Domain ve SSL yapılandırıldıktan sonra:

```env
SECURE_SSL_REDIRECT=true
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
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
make prod-up
```

## Operasyon Notları

### Nginx health

Nginx container healthcheck’i Django upstream’i değil, Nginx config/process durumunu doğrulamalıdır.

Önerilen:

```yaml
healthcheck:
  test: ["CMD-SHELL", "nginx -t >/dev/null 2>&1 || exit 1"]
```

### Web health

Web healthcheck şu endpoint’i kullanmalıdır:

```text
/api/health/
```

Bu endpoint şunları doğrular:

* Django çalışıyor
* Database erişilebilir
* Redis erişilebilir

### Outputs ve generated dosyalar

Generated media dosyaları şu dizinlerde tutulur:

```text
outputs/
media/
```

Pipeline generated dosyaları `FileOutputGuard` ile doğrular.

Sadece DB’de path olması yeterli kabul edilmez. Dosya fiziksel olarak var olmalı ve boş olmamalıdır.

## Manuel Post-Deploy Checklist

Her deploy sonrası kontrol et:

```text
[ ] docker ps healthy container gösteriyor
[ ] /nginx-health 200 dönüyor
[ ] /api/health/ 200 dönüyor
[ ] admin sayfası açılıyor
[ ] login çalışıyor
[ ] /api/auth/me/ çalışıyor
[ ] content list çalışıyor
[ ] Celery workerlar çalışıyor
[ ] Redis erişilebilir
[ ] PostgreSQL erişilebilir
[ ] Static dosyalar yükleniyor
[ ] Loglarda kritik hata yok
```

Loglar:

```bash
make prod-logs
```

Veya spesifik servis:

```bash
docker compose <compose-files> --env-file .env.prod logs -f web
docker compose <compose-files> --env-file .env.prod logs -f celery-video
docker compose <compose-files> --env-file .env.prod logs -f nginx
```

