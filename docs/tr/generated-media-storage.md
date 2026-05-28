# Generated Media Storage

Bu doküman Content Factory projesindeki generated media storage yaklaşımını açıklar.

Proje şu tip medya dosyaları üretir:

- Uzun video audio dosyaları
- Uzun video subtitle dosyaları
- Uzun video render çıktıları
- Shorts audio dosyaları
- Shorts video render çıktıları

Bu dosyalar büyük ve operasyonel olarak önemli olabileceği için pipeline doğrudan Docker volume veya local filesystem pathlerine sıkı bağlı kalmamalıdır.

Bu yüzden projeye storage abstraction katmanı eklenmiştir.

## Mevcut Hedef

Mevcut hedef iki storage tipini desteklemektir:

```text
local filesystem storage
S3-compatible object storage
```

S3-compatible storage şu sistemlerle çalışabilir:

- Local development için MinIO
- AWS S3
- Cloudflare R2
- DigitalOcean Spaces
- S3 uyumlu diğer providerlar

## Mevcut Durum

Tamamlananlar:

```text
[✓] Storage settings
[✓] Local storage backend
[✓] S3-compatible storage backend
[✓] GeneratedMediaStorageService abstraction
[✓] MinIO Docker Compose service
[✓] MinIO bucket bootstrap service
[✓] Storage smoke test management command
```

Henüz yapılmayanlar:

```text
[ ] Pipeline upload entegrasyonu
[ ] Media model storage key migration
[ ] Presigned URL tabanlı download akışı
[ ] Production object storage provider kararı
```

## Storage Backendleri

Aktif backend şu ayarla belirlenir:

```env
STORAGE_BACKEND=local
```

Desteklenen değerler:

```text
local
s3
```

## Local Backend

Local backend dosyaları container filesystem üzerinde saklar.

Örnek ayarlar:

```env
STORAGE_BACKEND=local
LOCAL_STORAGE_ROOT=/app
LOCAL_STORAGE_BASE_URL=http://localhost
```

Bu mod basit local geliştirme ve backward compatibility için kullanışlıdır.

## S3 / MinIO Backend

S3-compatible backend dosyaları object storage içinde saklar.

Local MinIO için örnek ayarlar:

```env
STORAGE_BACKEND=s3

S3_ENDPOINT_URL=http://minio:9000
S3_PUBLIC_ENDPOINT_URL=http://localhost:9000
S3_ACCESS_KEY_ID=minioadmin
S3_SECRET_ACCESS_KEY=minioadmin
S3_BUCKET_NAME=content-factory
S3_REGION_NAME=us-east-1
S3_USE_SSL=false
S3_PRESIGNED_URL_EXPIRES_SECONDS=900
```

MinIO console:

```text
http://localhost:9001
```

Varsayılan local bilgiler:

```text
minioadmin / minioadmin
```

## Compose Servisleri

Local MinIO servisi şurada tanımlıdır:

```text
docker/compose/minio.yml
```

Bucket bootstrap servisi şurada tanımlıdır:

```text
docker/compose/minio-init.yml
```

Bucket bootstrap servisi:

```text
1. MinIO healthy olana kadar bekler
2. Ayarlanan bucket yoksa oluşturur
3. Bucket’ı private tutar
```

Varsayılan bucket:

```text
content-factory
```

## Storage Service

Storage erişimi şu servis üzerinden yapılmalıdır:

```python
GeneratedMediaStorageService
```

Konum:

```text
apps/media/storage/service.py
```

Desteklenen işlemler:

```text
upload_file
exists
get_url
generate_presigned_url
download_file
```

Örnek upload:

```python
GeneratedMediaStorageService.upload_file(
    local_path="/tmp/rendered/video.mp4",
    key="outputs/content/12/video.mp4",
    content_type="video/mp4",
)
```

Varlık kontrolü:

```python
GeneratedMediaStorageService.exists(
    key="outputs/content/12/video.mp4",
)
```

URL üretme:

```python
GeneratedMediaStorageService.get_url(
    key="outputs/content/12/video.mp4",
)
```

Presigned URL üretme:

```python
GeneratedMediaStorageService.generate_presigned_url(
    key="outputs/content/12/video.mp4",
    expires_seconds=900,
)
```

Object download:

```python
GeneratedMediaStorageService.download_file(
    key="outputs/content/12/video.mp4",
    destination_path="/tmp/video.mp4",
)
```

## Storage Smoke Test

Mevcut storage backendini doğrulamak için management command vardır:

```bash
python manage.py storage_smoke_test
```

Bu komut şunları doğrular:

```text
[✓] upload
[✓] exists
[✓] get_url
[✓] presigned URL generation
[✓] download
[✓] downloaded content validation
```

Docker Compose ile çalıştırma:

```bash
docker compose \
  -f docker/compose/base.yml \
  -f docker/compose/postgres.yml \
  -f docker/compose/redis.yml \
  -f docker/compose/minio.yml \
  -f docker/compose/minio-init.yml \
  -f docker/compose/django.yml \
  -f docker/compose/workers.yml \
  -f docker/compose/local.yml \
  exec web python manage.py storage_smoke_test
```

Beklenen sonuç:

```text
Storage smoke test passed.
```

## Önemli Tasarım Kuralı

Storage abstraction artık hazırdır, fakat media pipeline henüz tamamen object storage’a taşınmamıştır.

Mevcut pipeline hâlâ şu gibi local filesystem pathlerine dosya yazabilir:

```text
outputs/
media/
```

Gelecekte istenen pipeline davranışı:

```text
1. FFmpeg/TTS geçici local dosyaya render eder
2. StorageService dosyayı object storage’a upload eder
3. Database storage key / metadata saklar
4. Download/preview endpointleri backend permission kontrolü yapar
5. Gelecekte opsiyonel olarak presigned URL döner
```

## Access Control

Generated media erişimi sadece object storage ile kontrol edilmemelidir.

Projede ownership tabanlı secure download endpointleri vardır:

```text
Content.created_by
ContentShort.content.created_by
```

Temel kural:

```text
admin -> tüm generated media dosyalarını indirebilir
owner -> kendi generated media dosyalarını indirebilir
non-owner -> forbidden
```

Object storage bucketları private kalmalıdır.

Backend, dosya response’u veya presigned URL dönmeden önce permission kontrolü yapmalıdır.

## Neden MinIO?

MinIO localde S3-compatible API verdiği için kullanılır.

Avantajları:

```text
[✓] S3 benzeri local development
[✓] Vendor lock-in yok
[✓] Docker Compose entegrasyonu kolay
[✓] AWS S3 / R2 / Spaces geçişine hazırlık sağlar
```

Önemli sınırlama:

```text
MinIO’yu aynı VPS üzerinde çalıştırmak, managed durable object storage kullanmakla aynı şey değildir.
```

Ciddi production için değerlendirilebilecek seçenekler:

```text
Cloudflare R2
AWS S3
DigitalOcean Spaces
```

## Production Önerisi

Kısa vadeli production:

```text
STORAGE_BACKEND=local
```

veya operasyonel olarak uygunsa MinIO.

Orta vadeli production:

```text
STORAGE_BACKEND=s3
```

managed S3-compatible provider ile.

Önerilen production yaklaşımı:

```text
private bucket
backend permission checks
büyük downloadlar için presigned URL
kısa expiration süresi
public bucket erişimi yok
```

## Sonraki Adımlar

Önerilen uygulama sırası:

```text
1. Mevcut secure download endpointleri koru
2. Media-related modellere storage key alanları ekle
3. Generated dosyaları GeneratedMediaStorageService ile upload et
4. Temporary render dosyalarını localde tut
5. Object keyleri database’de sakla
6. Presigned URL endpoint’i ekle
7. Generated media için Docker volume bağımlılığını azalt
```

## Operasyon Notları

Generated dosyalar commitlenmemelidir:

```gitignore
outputs/
media/
backups/
*.mp4
*.mp3
*.srt
*.ass
```

MinIO datası Docker volume içinde tutulur:

```text
minio_data
```

MinIO gerçek storage gibi kullanılacaksa ayrıca backup alınmalıdır.

Local development için MinIO volume silinerek sıfırlanabilir, fakat bu işlem stored objectleri siler.