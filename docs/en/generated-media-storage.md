# Generated Media Storage

This document describes the generated media storage strategy for Content Factory.

The project generates media files such as:

- Long video audio files
- Long video subtitle files
- Long video render outputs
- Shorts audio files
- Shorts video render outputs

Because these files can become large and operationally important, the project uses a storage abstraction instead of tightly coupling the pipeline to Docker volumes or local filesystem paths.

## Current Goal

The current goal is to support both:

```text
local filesystem storage
S3-compatible object storage
```

S3-compatible storage can be backed by:

- MinIO for local development
- AWS S3
- Cloudflare R2
- DigitalOcean Spaces
- Any compatible S3 provider

## Current Status

Implemented:

```text
[✓] Storage settings
[✓] Local storage backend
[✓] S3-compatible storage backend
[✓] GeneratedMediaStorageService abstraction
[✓] MinIO Docker Compose service
[✓] MinIO bucket bootstrap service
[✓] Storage smoke test management command
```

Not implemented yet:

```text
[ ] Pipeline upload integration
[ ] Media model storage key migration
[ ] Presigned URL based download flow
[ ] Production object storage provider decision
```

## Storage Backends

The active backend is controlled by:

```env
STORAGE_BACKEND=local
```

Supported values:

```text
local
s3
```

## Local Backend

Local backend stores files on the container filesystem.

Example settings:

```env
STORAGE_BACKEND=local
LOCAL_STORAGE_ROOT=/app
LOCAL_STORAGE_BASE_URL=http://localhost
```

This is useful for simple local development and backward compatibility.

## S3 / MinIO Backend

S3-compatible backend stores files in object storage.

Example local MinIO settings:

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

Default local credentials:

```text
minioadmin / minioadmin
```

## Compose Services

Local MinIO is defined in:

```text
docker/compose/minio.yml
```

Bucket bootstrap is defined in:

```text
docker/compose/minio-init.yml
```

The bucket bootstrap service:

```text
1. waits for MinIO to become healthy
2. creates the configured bucket if it does not exist
3. keeps the bucket private
```

Default bucket:

```text
content-factory
```

## Storage Service

Storage access should go through:

```python
GeneratedMediaStorageService
```

Location:

```text
apps/media/storage/service.py
```

Supported operations:

```text
upload_file
exists
get_url
generate_presigned_url
download_file
```

Example:

```python
GeneratedMediaStorageService.upload_file(
    local_path="/tmp/rendered/video.mp4",
    key="outputs/content/12/video.mp4",
    content_type="video/mp4",
)
```

Check existence:

```python
GeneratedMediaStorageService.exists(
    key="outputs/content/12/video.mp4",
)
```

Generate URL:

```python
GeneratedMediaStorageService.get_url(
    key="outputs/content/12/video.mp4",
)
```

Generate presigned URL:

```python
GeneratedMediaStorageService.generate_presigned_url(
    key="outputs/content/12/video.mp4",
    expires_seconds=900,
)
```

Download object:

```python
GeneratedMediaStorageService.download_file(
    key="outputs/content/12/video.mp4",
    destination_path="/tmp/video.mp4",
)
```

## Storage Smoke Test

A management command exists for validating the configured storage backend:

```bash
python manage.py storage_smoke_test
```

It verifies:

```text
[✓] upload
[✓] exists
[✓] get_url
[✓] presigned URL generation
[✓] download
[✓] downloaded content validation
```

Run with Docker Compose:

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

Expected result:

```text
Storage smoke test passed.
```

## Important Design Rule

The storage abstraction is now available, but the media pipeline is not yet fully migrated to object storage.

Current pipeline behavior may still write files to local filesystem paths such as:

```text
outputs/
media/
```

Future pipeline behavior should be:

```text
1. FFmpeg/TTS renders to a temporary local file
2. StorageService uploads the file to object storage
3. Database stores storage key / metadata
4. Download/preview endpoints use backend permission checks
5. Optional future flow returns presigned URLs
```

## Access Control

Generated media access is not controlled by object storage alone.

The project already has secure download endpoints based on ownership:

```text
Content.created_by
ContentShort.content.created_by
```

Basic rule:

```text
admin -> can download all generated media
owner -> can download own generated media
non-owner -> forbidden
```

Object storage buckets should remain private.

The backend should perform permission checks before returning a file response or a presigned URL.

## Why MinIO?

MinIO is used locally because it provides an S3-compatible API.

Benefits:

```text
[✓] S3-like local development
[✓] No vendor lock-in
[✓] Easy Docker Compose integration
[✓] Good preparation for AWS S3 / R2 / Spaces
```

Important limitation:

```text
Running MinIO on the same VPS is not the same as using durable managed object storage.
```

For serious production use, consider:

```text
Cloudflare R2
AWS S3
DigitalOcean Spaces
```

## Production Recommendation

Short-term production:

```text
STORAGE_BACKEND=local
```

or MinIO if operationally acceptable.

Medium-term production:

```text
STORAGE_BACKEND=s3
```

with a managed S3-compatible provider.

Recommended production approach:

```text
private bucket
backend permission checks
presigned URLs for large downloads
short expiration time
no public bucket access
```

## Next Steps

Recommended implementation order:

```text
1. Keep current secure download endpoints
2. Add storage key fields to media-related models
3. Upload generated files through GeneratedMediaStorageService
4. Keep temporary render files local
5. Store object keys in database
6. Add presigned URL endpoint
7. Remove direct dependency on Docker volumes for generated media
```

## Operational Notes

Do not commit generated files:

```gitignore
outputs/
media/
backups/
*.mp4
*.mp3
*.srt
*.ass
```

MinIO data is stored in the Docker volume:

```text
minio_data
```

If MinIO is used as real storage, it must be backed up.

For local development, MinIO can be reset by removing the Docker volume, but this deletes stored objects.