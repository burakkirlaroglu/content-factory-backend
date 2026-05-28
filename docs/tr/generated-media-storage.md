# Generated Media Storage

Bu doküman Content Factory projesindeki generated media storage yaklaşımını açıklar.

Proje şu tip medya dosyaları üretir:

- Uzun video audio dosyaları
- Uzun video subtitle dosyaları
- Uzun video render çıktıları
- Shorts audio dosyaları
- Shorts video render çıktıları

Bu dosyalar büyük ve operasyonel olarak önemli olabileceği için proje, media pipeline’ı doğrudan Docker volume’larına, public `/outputs` pathlerine veya kalıcı local filesystem pathlerine sıkı şekilde bağlamaz.

Bu yüzden projede storage abstraction katmanı kullanılır.

## Mevcut Storage Mimarisi

Generated media artık kalıcı filesystem çıktısı olarak ele alınmaz.

Mevcut mimari source assetleri, temporary render dosyalarını ve kalıcı generated media dosyalarını birbirinden ayırır.

```text
assets/media/
  Media pipeline tarafından kullanılan sabit input assetleri.

MEDIA_WORKDIR
  FFmpeg/TTS/subtitle/render işlemleri için geçici local çalışma dizini.

GeneratedMediaStorageService
  Kalıcı generated media storage abstraction.

ContentMediaAsset.audio_path
ContentMediaAsset.subtitle_path
ContentMediaAsset.video_path
ContentShort.audio_path
ContentShort.video_path
  Bu alanlar şu anda kalıcı local filesystem path değil, storage key saklar.
```

## Path Sorumlulukları

```text
assets/media/
  Kaynak assetler.
  Örnek: background video, intro music, outro music, short background music.

MEDIA_WORKDIR
  Geçici render çalışma alanı.
  Silinebilir.
  Kalıcı medya yedeği gibi düşünülmemelidir.

Storage backend
  Kalıcı generated media.
  Local filesystem, MinIO veya S3-compatible object storage olabilir.
```

## Mevcut Hedef

Mevcut hedef iki storage tipini desteklemektir:

```text
local filesystem storage
S3-compatible object storage
```

S3-compatible storage şu sistemlerle desteklenebilir:

- Local development için MinIO
- AWS S3
- Cloudflare R2
- DigitalOcean Spaces
- S3 uyumlu herhangi bir provider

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
[✓] Storage key builder
[✓] MEDIA_WORKDIR tabanlı temporary render dosyaları
[✓] Content audio output storage upload
[✓] Content subtitle output storage upload
[✓] Content video output storage upload
[✓] Short audio/video output storage upload
[✓] Secure generated media download endpoints
[✓] Ownership tabanlı generated media access control
[✓] Public /outputs serving kaldırıldı
```

Henüz yapılmayanlar:

```text
[ ] Presigned URL tabanlı download akışı
[ ] Production object storage provider kararı
[ ] Gelecekte opsiyonel *_path -> *_key field rename
```

## Önemli Kural

Generated media doğrudan `outputs/` klasöründen okunmamalıdır.

Generated media erişimi şu katmanlardan geçmelidir:

```text
GeneratedMediaStorageService
secure download endpoints
permission checks
```

`outputs/` artık kalıcı generated media storage location değildir.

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

Local backend objectleri container filesystem üzerinde `LOCAL_STORAGE_ROOT` altında saklar.

Örnek ayarlar:

```env
STORAGE_BACKEND=local
LOCAL_STORAGE_ROOT=/app
LOCAL_STORAGE_BASE_URL=http://localhost
```

Local backend basit local development ve backward compatibility için kullanışlıdır.

Local backend kullanılsa bile generated media, storage object gibi ele alınmalı ve `GeneratedMediaStorageService` üzerinden erişilmelidir.

## S3 / MinIO Backend

S3-compatible backend generated media dosyalarını object storage içinde saklar.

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

Varsayılan local kullanıcı bilgileri:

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

## Static Media Assets

Media pipeline tarafından kullanılan static input assetleri şu klasör altında tutulmalıdır:

```text
assets/media/
```

Önerilen yapı:

```text
assets/media/
  backgrounds/
    default-background.mp4
    intro-silent.mp4
  music/
    intro.mp3
    outro.mp3
    background.mp3
  fonts/
```

Bunlar kaynak/input assetlerdir, generated output değildir.

İlgili settings değerleri:

```env
MEDIA_ASSETS_ROOT=/app/assets/media

MEDIA_BACKGROUND_VIDEO_PATH=/app/assets/media/backgrounds/default-background.mp4
MEDIA_INTRO_VIDEO_PATH=/app/assets/media/backgrounds/intro-silent.mp4
MEDIA_INTRO_MUSIC_PATH=/app/assets/media/music/intro.mp3
MEDIA_OUTRO_MUSIC_PATH=/app/assets/media/music/outro.mp3
MEDIA_BACKGROUND_MUSIC_PATH=/app/assets/media/music/background.mp3
```

## Temporary Dosyalar

Temporary dosyalar şu dizin altında üretilir:

```env
MEDIA_WORKDIR=/tmp/content-factory
```

Örnekler:

```text
/tmp/content-factory/contents/{content_id}/audio.mp3
/tmp/content-factory/contents/{content_id}/subtitle.ass
/tmp/content-factory/contents/{content_id}/video.mp4

/tmp/content-factory/shorts/{short_id}/audio.mp3
/tmp/content-factory/shorts/{short_id}/video.mp4
```

Temporary dosyalar storage upload başarılı olduktan sonra silinebilir.

`MEDIA_WORKDIR` backup hedefi olarak değerlendirilmemelidir.

## Storage Key Formatları

Generated media sabit storage key formatlarıyla saklanır.

Örnekler:

```text
contents/{content_id}/audio/audio.mp3
contents/{content_id}/subtitles/subtitle.ass
contents/{content_id}/videos/video.mp4

shorts/{short_id}/audio/audio.mp3
shorts/{short_id}/videos/video.mp4
```

Mevcut database alanları hâlâ `*_path` isimlerini kullanır, ancak değerleri storage key olarak yorumlanmalıdır:

```text
ContentMediaAsset.audio_path
ContentMediaAsset.subtitle_path
ContentMediaAsset.video_path
ContentShort.audio_path
ContentShort.video_path
```

Gelecekte bu alanlar `*_key` olarak rename edilebilir, fakat mevcut mimari için bu zorunlu değildir.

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
    local_path="/tmp/content-factory/contents/12/video.mp4",
    key="contents/12/videos/video.mp4",
    content_type="video/mp4",
)
```

Varlık kontrolü:

```python
GeneratedMediaStorageService.exists(
    key="contents/12/videos/video.mp4",
)
```

URL üretme:

```python
GeneratedMediaStorageService.get_url(
    key="contents/12/videos/video.mp4",
)
```

Presigned URL üretme:

```python
GeneratedMediaStorageService.generate_presigned_url(
    key="contents/12/videos/video.mp4",
    expires_seconds=900,
)
```

Object download:

```python
GeneratedMediaStorageService.download_file(
    key="contents/12/videos/video.mp4",
    destination_path="/tmp/content-factory/contents/12/downloads/video.mp4",
)
```

## Media Pipeline Akışı

Mevcut content media akışı:

```text
1. TTS / subtitle / FFmpeg, MEDIA_WORKDIR altında temporary local dosya üretir.
2. Task temporary dosyayı doğrular.
3. Task sabit bir storage key üretir.
4. GeneratedMediaStorageService temporary dosyayı upload eder.
5. Database mevcut media field içinde storage key saklar.
6. Temporary dosya silinebilir.
```

Mevcut short media akışı:

```text
1. ShortVideoService temporary short audio/video dosyalarını MEDIA_WORKDIR altında üretir.
2. Short task temporary dosyaları doğrular.
3. Task iki dosyayı da GeneratedMediaStorageService üzerinden upload eder.
4. ContentShort.audio_path ve ContentShort.video_path storage key saklar.
5. Temporary dosyalar silinebilir.
```

## Secure Downloads

Generated media download işlemleri authenticated backend endpointleri üzerinden yapılır.

Örnekler:

```text
GET /api/contents/{content_id}/download/audio/
GET /api/contents/{content_id}/download/subtitle/
GET /api/contents/{content_id}/download/video/

GET /api/shorts/{short_id}/download/audio/
GET /api/shorts/{short_id}/download/video/
```

Download akışı:

```text
1. User authentication kontrol edilir.
2. Ownership/role permission kontrol edilir.
3. Storage key database’den okunur.
4. Object, GeneratedMediaStorageService üzerinden kontrol edilir.
5. Object temporary local dosyaya indirilir.
6. FileResponse dosyayı kullanıcıya stream eder.
```

Gelecekte aynı permission kontrollerinden sonra presigned URL dönen bir versiyon eklenebilir.

## Access Control

Generated media erişimi sadece object storage ile kontrol edilmez.

Projede ownership tabanlı secure download endpointleri kullanılır:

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

## Storage Smoke Test

Yapılandırılmış storage backendini doğrulamak için management command vardır:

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

## Neden MinIO?

MinIO localde S3-compatible API sağladığı için kullanılır.

Avantajları:

```text
[✓] S3 benzeri local development
[✓] Vendor lock-in yok
[✓] Docker Compose entegrasyonu kolay
[✓] AWS S3 / R2 / Spaces geçişine hazırlık sağlar
```

Önemli sınırlama:

```text
MinIO’yu aynı VPS üzerinde çalıştırmak, durable managed object storage kullanmakla aynı şey değildir.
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

## Backup Notları

Generated media artık `outputs/` klasöründen yedeklenmez.

Kalıcı generated media, yapılandırılmış storage backend üzerinden saklanır.

Backup sorumlulukları:

```text
Database
  Zorunlu.

Object storage
  Generated media korunacaksa zorunlu.

assets/media/
  Genellikle Git ile version edilir, fakat server üzerinde override ediliyorsa yedeklenebilir.

MEDIA_WORKDIR
  Gerekli değildir. Sadece temporary workspace’tir.
```

MinIO gerçek storage gibi kullanılacaksa MinIO data volume mutlaka yedeklenmelidir.

MinIO datası Docker volume içinde tutulur:

```text
minio_data
```

Local development için MinIO Docker volume silinerek sıfırlanabilir, fakat bu işlem stored objectleri siler.

## Operasyon Notları

Runtime/generated dosyalar commitlenmemelidir:

```gitignore
/outputs/
/media/
/backups/
/tmp/
*.mp4
*.mp3
*.srt
*.ass
```

Uygun olduğu durumlarda source assetler version edilmelidir:

```text
assets/media/backgrounds/
assets/media/music/
assets/media/fonts/
```

Büyük binary assetler konusunda dikkatli olunmalıdır. Eğer bu dosyalar Git için fazla büyürse şu seçenekler değerlendirilebilir:

```text
Git LFS
managed object storage
release artifacts
```

## Sonraki Adımlar

Bu noktadan sonraki önerilen uygulama sırası:

```text
1. Secure download endpointlerini koru.
2. Generated media bucketlarını private tut.
3. Büyük downloadlar için presigned URL endpoint’i ekle.
4. Production object storage provider kararını ver.
5. Gelecekte opsiyonel olarak *_path alanlarını *_key şeklinde rename et.
6. Gerekirse scheduled storage cleanup/audit taskları ekle.
```