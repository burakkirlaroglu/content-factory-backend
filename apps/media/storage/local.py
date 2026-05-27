# apps/media/storage/local.py

from __future__ import annotations

import shutil
from pathlib import Path
from urllib.parse import quote

from django.conf import settings

from apps.media.storage.base import BaseGeneratedMediaStorage, ObjectNotFoundError


class LocalGeneratedMediaStorage(BaseGeneratedMediaStorage):
    def __init__(self):
        self.root = Path(settings.LOCAL_STORAGE_ROOT)
        self.base_url = (settings.LOCAL_STORAGE_BASE_URL or "").rstrip("/")

    def upload_file(
        self,
        *,
        local_path: str | Path,
        key: str,
        content_type: str | None = None,
    ) -> str:
        source_path = Path(local_path)

        if not source_path.exists() or not source_path.is_file():
            raise ObjectNotFoundError(f"Local source file does not exist: {source_path}")

        destination_path = self._resolve_key(key)
        destination_path.parent.mkdir(parents=True, exist_ok=True)

        if source_path.resolve() != destination_path.resolve():
            shutil.copy2(source_path, destination_path)

        return key

    def exists(self, *, key: str) -> bool:
        path = self._resolve_key(key)
        return path.exists() and path.is_file() and path.stat().st_size > 0

    def get_url(self, *, key: str) -> str:
        if not self.base_url:
            return key

        return f"{self.base_url}/{quote(key.lstrip('/'))}"

    def generate_presigned_url(
        self,
        *,
        key: str,
        expires_seconds: int | None = None,
    ) -> str:
        return self.get_url(key=key)

    def download_file(
        self,
        *,
        key: str,
        destination_path: str | Path,
    ) -> Path:
        source_path = self._resolve_key(key)

        if not source_path.exists() or not source_path.is_file():
            raise ObjectNotFoundError(f"Local object does not exist: {key}")

        destination = Path(destination_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, destination)

        return destination

    def _resolve_key(self, key: str) -> Path:
        clean_key = key.lstrip("/")
        return self.root / clean_key