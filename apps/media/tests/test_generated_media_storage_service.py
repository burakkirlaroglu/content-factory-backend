# apps/media/tests/test_generated_media_storage_service.py

import pytest
from django.test import override_settings

from apps.media.storage.base import ObjectNotFoundError
from apps.media.storage.service import GeneratedMediaStorageService


def test_local_storage_upload_and_exists(tmp_path):
    source = tmp_path / "tmp" / "video.mp4"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"fake-video")

    with override_settings(
        STORAGE_BACKEND="local",
        LOCAL_STORAGE_ROOT=tmp_path,
        LOCAL_STORAGE_BASE_URL="http://localhost",
    ):
        key = GeneratedMediaStorageService.upload_file(
            local_path=source,
            key="outputs/content/1/video.mp4",
            content_type="video/mp4",
        )

        assert key == "outputs/content/1/video.mp4"
        assert GeneratedMediaStorageService.exists(key=key) is True

        url = GeneratedMediaStorageService.get_url(key=key)
        assert url == "http://localhost/outputs/content/1/video.mp4"


def test_local_storage_upload_rejects_missing_file(tmp_path):
    missing_file = tmp_path / "missing.mp4"

    with override_settings(
        STORAGE_BACKEND="local",
        LOCAL_STORAGE_ROOT=tmp_path,
        LOCAL_STORAGE_BASE_URL="http://localhost",
    ):
        with pytest.raises(ObjectNotFoundError):
            GeneratedMediaStorageService.upload_file(
                local_path=missing_file,
                key="outputs/content/1/video.mp4",
            )


def test_local_storage_download_file(tmp_path):
    source = tmp_path / "outputs" / "content" / "1" / "video.mp4"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"fake-video")

    destination = tmp_path / "downloads" / "video.mp4"

    with override_settings(
        STORAGE_BACKEND="local",
        LOCAL_STORAGE_ROOT=tmp_path,
        LOCAL_STORAGE_BASE_URL="http://localhost",
    ):
        result = GeneratedMediaStorageService.download_file(
            key="outputs/content/1/video.mp4",
            destination_path=destination,
        )

    assert result == destination
    assert destination.exists()
    assert destination.read_bytes() == b"fake-video"


def test_generated_media_storage_rejects_unknown_backend(settings):
    settings.STORAGE_BACKEND = "banana"

    with pytest.raises(ValueError):
        GeneratedMediaStorageService.get_backend()