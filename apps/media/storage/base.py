# apps/media/storage/base.py

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class StorageBackendError(Exception):
    pass


class ObjectNotFoundError(StorageBackendError):
    pass


class BaseGeneratedMediaStorage(ABC):
    @abstractmethod
    def upload_file(
        self,
        *,
        local_path: str | Path,
        key: str,
        content_type: str | None = None,
    ) -> str:
        raise NotImplementedError

    @abstractmethod
    def exists(self, *, key: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def get_url(self, *, key: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def generate_presigned_url(
        self,
        *,
        key: str,
        expires_seconds: int | None = None,
    ) -> str:
        raise NotImplementedError

    @abstractmethod
    def download_file(
        self,
        *,
        key: str,
        destination_path: str | Path,
    ) -> Path:
        raise NotImplementedError