# apps/media/storage/service.py

from __future__ import annotations

from pathlib import Path

from django.conf import settings

from apps.media.storage.base import BaseGeneratedMediaStorage
from apps.media.storage.local import LocalGeneratedMediaStorage
from apps.media.storage.s3 import S3GeneratedMediaStorage


class GeneratedMediaStorageService:
    @classmethod
    def get_backend(cls) -> BaseGeneratedMediaStorage:
        backend = settings.STORAGE_BACKEND

        if backend == "local":
            return LocalGeneratedMediaStorage()

        if backend == "s3":
            return S3GeneratedMediaStorage()

        raise ValueError(f"Unsupported STORAGE_BACKEND: {backend}")

    @classmethod
    def upload_file(
        cls,
        *,
        local_path: str | Path,
        key: str,
        content_type: str | None = None,
    ) -> str:
        return cls.get_backend().upload_file(
            local_path=local_path,
            key=key,
            content_type=content_type,
        )

    @classmethod
    def exists(cls, *, key: str) -> bool:
        return cls.get_backend().exists(key=key)

    @classmethod
    def get_url(cls, *, key: str) -> str:
        return cls.get_backend().get_url(key=key)

    @classmethod
    def generate_presigned_url(
        cls,
        *,
        key: str,
        expires_seconds: int | None = None,
    ) -> str:
        return cls.get_backend().generate_presigned_url(
            key=key,
            expires_seconds=expires_seconds,
        )

    @classmethod
    def download_file(
        cls,
        *,
        key: str,
        destination_path: str | Path,
    ) -> Path:
        return cls.get_backend().download_file(
            key=key,
            destination_path=destination_path,
        )