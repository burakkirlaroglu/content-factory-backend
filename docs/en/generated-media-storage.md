# Generated Media Storage

This document describes the generated media storage strategy for Content Factory.

The project generates media files such as:

- Long video audio files
- Long video subtitle files
- Long video render outputs
- Shorts audio files
- Shorts video render outputs

Because these files can become large and operationally important, the project uses a storage abstraction instead of tightly coupling the media pipeline to Docker volumes, public `/outputs` paths, or permanent local filesystem paths.

## Current Storage Architecture

Generated media is no longer treated as permanent filesystem output.

The current architecture separates source assets, temporary render files, and permanent generated media.

```text
assets/media/
  Static input assets used by the media pipeline.

MEDIA_WORKDIR
  Temporary local working directory for FFmpeg/TTS/subtitle/render operations.

GeneratedMediaStorageService
  Permanent generated media storage abstraction.

ContentMediaAsset.audio_path
ContentMediaAsset.subtitle_path
ContentMediaAsset.video_path
ContentShort.audio_path
ContentShort.video_path
  These fields currently store storage keys, not permanent local filesystem paths.
```

## Path Responsibilities

```text
assets/media/
  Source assets.
  Example: background videos, intro music, outro music, short background music.

MEDIA_WORKDIR
  Temporary render workspace.
  Safe to delete.
  Should not be backed up as permanent media.

Storage backend
  Permanent generated media.
  Can be local filesystem, MinIO, or S3-compatible object storage.
```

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
[✓] Storage key builder
[✓] MEDIA_WORKDIR-based temporary render files
[✓] Content audio output storage upload
[✓] Content subtitle output storage upload
[✓] Content video output storage upload
[✓] Short audio/video output storage upload
[✓] Secure generated media download endpoints
[✓] Ownership-based generated media access control
[✓] Public /outputs serving removed
```

Not implemented yet:

```text
[ ] Presigned URL based download flow
[ ] Production object storage provider decision
[ ] Optional future field rename from *_path to *_key
```

## Important Rule

Do not read generated media directly from `outputs/`.

Generated media access must go through:

```text
GeneratedMediaStorageService
secure download endpoints
permission checks
```

`outputs/` is not a permanent generated media storage location anymore.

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

Local backend stores objects on the container filesystem under `LOCAL_STORAGE_ROOT`.

Example settings:

```env
STORAGE_BACKEND=local
LOCAL_STORAGE_ROOT=/app
LOCAL_STORAGE_BASE_URL=http://localhost
```

Local backend is useful for simple local development and backward compatibility.

Even with local backend, generated media should be treated as storage objects and accessed through `GeneratedMediaStorageService`.

## S3 / MinIO Backend

S3-compatible backend stores generated media in object storage.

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

## Static Media Assets

Static input assets used by the media pipeline should live under:

```text
assets/media/
```

Recommended structure:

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

These are source/input assets, not generated outputs.

Relevant settings:

```env
MEDIA_ASSETS_ROOT=/app/assets/media

MEDIA_BACKGROUND_VIDEO_PATH=/app/assets/media/backgrounds/default-background.mp4
MEDIA_INTRO_VIDEO_PATH=/app/assets/media/backgrounds/intro-silent.mp4
MEDIA_INTRO_MUSIC_PATH=/app/assets/media/music/intro.mp3
MEDIA_OUTRO_MUSIC_PATH=/app/assets/media/music/outro.mp3
MEDIA_BACKGROUND_MUSIC_PATH=/app/assets/media/music/background.mp3
```

## Temporary Files

Temporary files are generated under:

```env
MEDIA_WORKDIR=/tmp/content-factory
```

Examples:

```text
/tmp/content-factory/contents/{content_id}/audio.mp3
/tmp/content-factory/contents/{content_id}/subtitle.ass
/tmp/content-factory/contents/{content_id}/video.mp4

/tmp/content-factory/shorts/{short_id}/audio.mp3
/tmp/content-factory/shorts/{short_id}/video.mp4
```

Temporary files can be removed after successful upload to storage.

`MEDIA_WORKDIR` should not be treated as a backup target.

## Storage Keys

Generated media is stored using stable storage keys.

Examples:

```text
contents/{content_id}/audio/audio.mp3
contents/{content_id}/subtitles/subtitle.ass
contents/{content_id}/videos/video.mp4

shorts/{short_id}/audio/audio.mp3
shorts/{short_id}/videos/video.mp4
```

The current database fields still use `*_path` names, but their values should be interpreted as storage keys:

```text
ContentMediaAsset.audio_path
ContentMediaAsset.subtitle_path
ContentMediaAsset.video_path
ContentShort.audio_path
ContentShort.video_path
```

A future migration may rename these fields to `*_key`, but this is not required for the current architecture.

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

Example upload:

```python
GeneratedMediaStorageService.upload_file(
    local_path="/tmp/content-factory/contents/12/video.mp4",
    key="contents/12/videos/video.mp4",
    content_type="video/mp4",
)
```

Check existence:

```python
GeneratedMediaStorageService.exists(
    key="contents/12/videos/video.mp4",
)
```

Generate URL:

```python
GeneratedMediaStorageService.get_url(
    key="contents/12/videos/video.mp4",
)
```

Generate presigned URL:

```python
GeneratedMediaStorageService.generate_presigned_url(
    key="contents/12/videos/video.mp4",
    expires_seconds=900,
)
```

Download object:

```python
GeneratedMediaStorageService.download_file(
    key="contents/12/videos/video.mp4",
    destination_path="/tmp/content-factory/contents/12/downloads/video.mp4",
)
```

## Media Pipeline Flow

Current content media flow:

```text
1. TTS / subtitle / FFmpeg renders a temporary local file under MEDIA_WORKDIR.
2. The task validates the temporary file.
3. The task builds a stable storage key.
4. GeneratedMediaStorageService uploads the temporary file.
5. The database stores the storage key in the existing media field.
6. The temporary file can be removed.
```

Current short media flow:

```text
1. ShortVideoService renders temporary short audio/video under MEDIA_WORKDIR.
2. The short task validates the temporary files.
3. The task uploads both files through GeneratedMediaStorageService.
4. ContentShort.audio_path and ContentShort.video_path store storage keys.
5. Temporary files can be removed.
```

## Secure Downloads

Generated media downloads go through authenticated backend endpoints.

Examples:

```text
GET /api/contents/{content_id}/download/audio/
GET /api/contents/{content_id}/download/subtitle/
GET /api/contents/{content_id}/download/video/

GET /api/shorts/{short_id}/download/audio/
GET /api/shorts/{short_id}/download/video/
```

Download flow:

```text
1. User authentication is checked.
2. Ownership/role permission is checked.
3. The storage key is read from the database.
4. The object is checked through GeneratedMediaStorageService.
5. The object is downloaded to a temporary local file.
6. FileResponse streams the file to the user.
```

A future version may return presigned URLs after the same permission checks.

## Access Control

Generated media access is not controlled by object storage alone.

The project uses secure download endpoints based on ownership:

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

The backend must perform permission checks before returning a file response or a presigned URL.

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

## Backup Notes

Generated media is no longer backed up from `outputs/`.

Permanent generated media is stored through the configured storage backend.

Backup responsibilities:

```text
Database
  Required.

Object storage
  Required if generated media must be preserved.

assets/media/
  Usually versioned in Git, but can also be backed up if overridden on server.

MEDIA_WORKDIR
  Not required. Temporary workspace only.
```

If MinIO is used as real storage, the MinIO data volume must be backed up.

MinIO data is stored in the Docker volume:

```text
minio_data
```

For local development, MinIO can be reset by removing the Docker volume, but this deletes stored objects.

## Operational Notes

Do not commit runtime/generated files:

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

Keep source assets versioned when appropriate:

```text
assets/media/backgrounds/
assets/media/music/
assets/media/fonts/
```

Be careful with large binary assets. If they become too large for Git, consider:

```text
Git LFS
managed object storage
release artifacts
```

## Next Steps

Recommended implementation order from this point:

```text
1. Keep secure download endpoints.
2. Keep generated media buckets private.
3. Add presigned URL endpoint for large downloads.
4. Decide production object storage provider.
5. Optionally rename *_path fields to *_key in a future migration.
6. Add scheduled storage cleanup/audit tasks if needed.
```