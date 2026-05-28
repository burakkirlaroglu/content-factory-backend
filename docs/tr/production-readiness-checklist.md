# Production Readiness Checklist

Bu doküman Content Factory projesinin ilk VPS deploy öncesi minimum production readiness kontrol listesidir.

Amaç ilk günden mükemmel bir production platformu kurmak değildir.

Amaç şu özelliklere sahip bir sistemi canlıya almaktır:

```text
yeterince güvenli
uçtan uca çalışan
geri alınabilir
yeterince gözlemlenebilir
backup bilinci olan
operasyonu basit
```

## 1. Runtime Profili

Production-like runtime şu Compose zinciriyle ayağa kalkar:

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

## 2. Production Environment

`.env.prod` dosyasında gerçek production değerleri bulunmalıdır.

Zorunlu temel değerler:

```text
DJANGO_SETTINGS_MODULE=config.settings.prod
SECRET_KEY
ALLOWED_HOSTS
CSRF_TRUSTED_ORIGINS
CORS_ALLOWED_ORIGINS
DEBUG=false
```

Zorunlu database değerleri:

```text
POSTGRES_DB
POSTGRES_USER
POSTGRES_PASSWORD
POSTGRES_HOST=db
POSTGRES_PORT=5432
```

Zorunlu Celery / Redis değerleri:

```text
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
```

Zorunlu dış API değerleri:

```text
OPENAI_API_KEY
ELEVENLABS_API_KEY
ELEVEN_VOICE_EMMA
ELEVEN_VOICE_DAVID
```

Mevcut VPS MinIO kurulumu için zorunlu storage değerleri:

```text
STORAGE_BACKEND=s3
S3_ENDPOINT_URL=http://minio:9000
S3_ACCESS_KEY_ID
S3_SECRET_ACCESS_KEY
S3_BUCKET_NAME=content-factory
S3_REGION_NAME=us-east-1
S3_USE_SSL=false
```

## 3. Local Production-Like Test

Localde production profilini HTTP üzerinden test ederken şu değerler kullanılabilir:

```text
SECURE_SSL_REDIRECT=false
SESSION_COOKIE_SECURE=false
CSRF_COOKIE_SECURE=false
SECURE_HSTS_SECONDS=0
```

Gerçek HTTPS production deploy için şu değerler kullanılmalıdır:

```text
SECURE_SSL_REDIRECT=true
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
SECURE_HSTS_SECONDS=3600
```

İlk deploy sırasında HSTS preload açılmamalıdır.

Önerilen HSTS geçişi:

```text
ilk deploy:         SECURE_HSTS_SECONDS=3600
doğrulama sonrası:  SECURE_HSTS_SECONDS=86400
sonra:              SECURE_HSTS_SECONDS=2592000
olgun production:   SECURE_HSTS_SECONDS=31536000
```

## 4. Production Compose Komutları

Final Compose config kontrolü:

```bash
make prod-config
```

Production-like stack ayağa kaldırma:

```bash
make prod-up-d
```

Production-like stack durdurma:

```bash
make prod-down
```

Servisleri listeleme:

```bash
make prod-ps
```

Logları takip etme:

```bash
make prod-logs
```

Production smoke test:

```bash
make prod-smoke
```

## 5. Health Checks

Aşağıdaki endpointler `200` dönmelidir:

```text
GET http://localhost/nginx-health
GET http://localhost/api/health/
```

Beklenen komutlar:

```bash
make prod-health
make prod-nginx-test
```

Nginx, requestleri Gunicorn/Django’ya şu zincirle iletmelidir:

```text
nginx -> web:8000
```

Production-like modda uygulama public Django runserver üzerinden test edilmemelidir.

## 6. Django Production Check

Çalıştır:

```bash
make prod-check
```

Kritik kontroller:

```text
DEBUG=false
SECRET_KEY güçlü
ALLOWED_HOSTS ayarlı
SESSION_COOKIE_SECURE HTTPS production için doğru yapılandırılmış
CSRF_COOKIE_SECURE HTTPS production için doğru yapılandırılmış
SECURE_SSL_REDIRECT HTTPS production için doğru yapılandırılmış
HSTS geçişi bilinçli şekilde yapılmış
```

Local production-like HTTP testte HTTPS-only ayarlar bilinçli olarak kapatılabilir.

Gerçek VPS production’da SSL yapılandırıldıktan sonra HTTPS-only ayarlar açılmalıdır.

## 7. MinIO / Storage Check

Mevcut ilk VPS deploy, Docker Compose içindeki MinIO’yu kullanır.

Storage smoke test:

```bash
make prod-storage-smoke
```

Beklenen sonuç:

```text
Storage smoke test passed.
```

Storage beklentileri:

```text
web minio:9000 erişebilmeli
workers minio:9000 erişebilmeli
minio-init bucket oluşturmalı
bucket private kalmalı
frontend doğrudan MinIO URL kullanmamalı
downloadlar backend permission-controlled endpointleri üzerinden yapılmalı
```

VPS üzerinde MinIO portları public açılmamalıdır.

Önerilen binding:

```text
127.0.0.1:9000:9000
127.0.0.1:9001:9001
```

MinIO console’a SSH tunnel ile eriş:

```bash
ssh -L 9001:localhost:9001 user@server-ip
```

Sonra aç:

```text
http://localhost:9001
```

## 8. Generated Media Flow

Content media flow uçtan uca çalışmalıdır:

```text
manual content oluştur
manual conversation submit et
pipeline başlat
audio üret
subtitle üret
video render et
generated media MinIO içinde saklansın
audio backend endpoint üzerinden indirilebilsin
subtitle backend endpoint üzerinden indirilebilsin
video backend endpoint üzerinden indirilebilsin
```

Beklenen storage key formatları:

```text
contents/{content_id}/audio/audio.mp3
contents/{content_id}/subtitles/subtitle.ass
contents/{content_id}/videos/video.mp4
```

Short media flow uçtan uca çalışmalıdır:

```text
short oluştur
short audio/video render et
short media MinIO içinde saklansın
short audio backend endpoint üzerinden indirilebilsin
short video backend endpoint üzerinden indirilebilsin
```

Beklenen storage key formatları:

```text
shorts/{short_id}/audio/audio.mp3
shorts/{short_id}/videos/video.mp4
```

## 9. Auth ve Permission Kontrolü

Deploy öncesi şu kurallar manuel olarak doğrulanmalıdır:

```text
anonymous user protected endpointlere erişememeli
viewer maliyetli media generation işlemi yapamamalı
editor content oluşturabilmeli
editor kendi generated media dosyalarını indirebilmeli
non-owner başka kullanıcının generated media dosyasını indirememeli
admin tüm generated media dosyalarını indirebilmeli
admin/devtools endpointleri public olmamalı
```

Generated media download endpointleri:

```text
GET /api/contents/{content_id}/download/audio/
GET /api/contents/{content_id}/download/subtitle/
GET /api/contents/{content_id}/download/video/

GET /api/shorts/{short_id}/download/audio/
GET /api/shorts/{short_id}/download/video/
```

Frontend `audio_path`, `subtitle_path` ve `video_path` alanlarını public URL olarak değil, storage key olarak yorumlamalıdır.

## 10. External API Kontrolü

Workerlar gerekli dış API’lere erişebilmelidir:

```text
OpenAI API
ElevenLabs API
YouTube API
```

Gerektiğinde container içinden kontrol et:

```bash
make prod-web-shell
```

Sonra:

```bash
curl -I https://api.openai.com
```

DNS veya network hatası varsa Docker networkleri ve worker service networkleri kontrol edilmelidir.

Beklenen network davranışı:

```text
web: public_net + data_net
workers: public_net + data_net
db: data_net
redis: data_net
minio: public_net + data_net
nginx: public_net
```

## 11. Minimum Backup

İlk production MVP için backup alınması gerekenler:

```text
PostgreSQL database
MinIO data
.env.prod Git dışında güvenli yerde
server-specific override varsa assets/media
```

`MEDIA_WORKDIR` backup hedefi değildir.

Sadece temporary workspace’tir.

Minimum backup stratejisi:

```text
günlük PostgreSQL dump
günlük MinIO backup veya volume backup
.env.prod dosyasının güvenli manuel kopyası
restore komutu dokümante edilmiş
```

Bir backup, en az bir kez restore testinden geçmeden güvenilir kabul edilmemelidir.

## 12. Loglar

Logları kontrol et:

```bash
make prod-logs
```

Servis bazlı loglar:

```bash
make prod-logs-web
make prod-logs-nginx
make prod-logs-minio
make prod-logs-default
make prod-logs-llm
make prod-logs-audio
make prod-logs-video
```

Beklenen gözlemler:

```text
web Gunicorn ile boot ediyor
nginx 502 dönmüyor
db healthy
redis healthy
minio healthy
minio-init bucket oluşturuyor
celery workerlar kendi queue’larını dinliyor
failed pipeline stepleri error_message yazıyor
```

## 13. Secret Güvenliği

Deploy öncesi secretlar commitlenmediği doğrulanmalıdır:

```bash
git grep -n "sk-"
git grep -n "OPENAI_API_KEY"
git grep -n "ELEVENLABS"
git grep -n "SECRET_KEY"
git grep -n "PASSWORD"
```

Şu dosyalar gerçek değerlerle commitlenmemelidir:

```text
.env
.env.prod
token.json
client_secret.json
credentials.json
```

Sadece example dosyalar commitlenmelidir.

## 14. Nginx

Mevcut production-like Nginx davranışı:

```text
80 portunu dinler
/static/ servis eder
gerekiyorsa /media/ servis eder
tüm application requestlerini web:8000 adresine proxy eder
/nginx-health sağlar
/outputs/ servis etmez
```

Önemli:

```text
generated media /outputs altında public değildir
downloadlar authenticated backend endpointleri üzerinden yapılır
```

Gerçek VPS production + HTTPS aşamasında sonra şunlar eklenecektir:

```text
TLS certificates
HTTP -> HTTPS redirect
real server_name
secure cookie settings
HSTS rollout
```

## 15. Deploy Kabul Kriterleri

İlk VPS deploy kabul edilebilir sayılmadan önce:

```text
[ ] make prod-config çalışıyor
[ ] make prod-up-d çalışıyor
[ ] make prod-ps beklenen servisleri gösteriyor
[ ] make prod-health 200 dönüyor
[ ] make prod-nginx-test geçiyor
[ ] make prod-check beklenmeyen kritik uyarı vermiyor
[ ] make prod-storage-smoke geçiyor
[ ] frontend login çalışıyor
[ ] content create flow çalışıyor
[ ] manual conversation submit çalışıyor
[ ] pipeline audio/subtitle/video tamamlıyor
[ ] generated media download çalışıyor
[ ] short generation çalışıyor
[ ] short media download çalışıyor
[ ] non-owner download 403 dönüyor
[ ] backup scriptleri mevcut
[ ] secretlar commitlenmemiş
```

## 16. İlk Deploy Sonrasına Bırakılabilecekler

Aşağıdaki maddeler önemlidir, fakat ilk çalışan deploy sonrasına bırakılabilir:

```text
Sentry entegrasyonu
Telegram/Slack alertleri
Grafana/Loki
presigned URL download
managed object storage migration
advanced permission matrix
storage cleanup/audit jobları
background asset management UI
daha iyi frontend preview playerları
```