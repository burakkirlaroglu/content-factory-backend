# apps/media/management/commands/storage_smoke_test.py

from pathlib import Path

from django.core.management.base import BaseCommand
from django.conf import settings

from apps.media.storage.service import GeneratedMediaStorageService


class Command(BaseCommand):
    help = "Run generated media storage smoke test."

    def handle(self, *args, **options):
        tmp_dir = Path(settings.BASE_DIR) / "tmp" / "storage-smoke"
        tmp_dir.mkdir(parents=True, exist_ok=True)

        source_file = tmp_dir / "sample.txt"
        source_file.write_text("content-factory-storage-smoke", encoding="utf-8")

        key = "smoke-tests/storage-smoke/sample.txt"

        self.stdout.write(f"Storage backend: {settings.STORAGE_BACKEND}")
        self.stdout.write(f"Uploading file: {source_file}")
        self.stdout.write(f"Storage key: {key}")

        uploaded_key = GeneratedMediaStorageService.upload_file(
            local_path=source_file,
            key=key,
            content_type="text/plain",
        )

        exists = GeneratedMediaStorageService.exists(key=uploaded_key)

        if not exists:
            raise RuntimeError(f"Uploaded object does not exist: {uploaded_key}")

        url = GeneratedMediaStorageService.get_url(key=uploaded_key)
        presigned_url = GeneratedMediaStorageService.generate_presigned_url(
            key=uploaded_key,
            expires_seconds=300,
        )

        download_path = tmp_dir / "downloaded-sample.txt"

        GeneratedMediaStorageService.download_file(
            key=uploaded_key,
            destination_path=download_path,
        )

        if download_path.read_text(encoding="utf-8") != "content-factory-storage-smoke":
            raise RuntimeError("Downloaded file content does not match.")

        self.stdout.write(self.style.SUCCESS("Storage smoke test passed."))
        self.stdout.write(f"URL: {url}")
        self.stdout.write(f"Presigned URL: {presigned_url}")