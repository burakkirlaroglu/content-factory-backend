# apps/media/tests/test_file_output_guard.py

import pytest
from django.test import override_settings

from apps.media.services.file_output_guard import (
    FileOutputGuard,
    GeneratedFileEmptyError,
    GeneratedFileMissingError,
)


def test_file_output_guard_returns_false_for_empty_path():
    assert FileOutputGuard.exists(None) is False
    assert FileOutputGuard.exists("") is False
    assert FileOutputGuard.exists_and_not_empty(None) is False
    assert FileOutputGuard.exists_and_not_empty("") is False


def test_file_output_guard_resolves_relative_temp_path(tmp_path):
    relative_path = "tmp/content-factory/audio/test.mp3"

    with override_settings(BASE_DIR=tmp_path):
        resolved = FileOutputGuard.resolve_path(relative_path)

    assert resolved == tmp_path / relative_path


def test_file_output_guard_keeps_absolute_path(tmp_path):
    absolute_path = tmp_path / "test.mp3"

    resolved = FileOutputGuard.resolve_path(str(absolute_path))

    assert resolved == absolute_path


def test_file_output_guard_detects_existing_non_empty_temp_file(tmp_path):
    file_path = tmp_path / "tmp" / "content-factory" / "audio" / "test.mp3"
    file_path.parent.mkdir(parents=True)
    file_path.write_bytes(b"fake-audio")

    with override_settings(BASE_DIR=tmp_path):
        assert FileOutputGuard.exists("tmp/content-factory/audio/test.mp3") is True
        assert (
            FileOutputGuard.exists_and_not_empty(
                "tmp/content-factory/audio/test.mp3"
            )
            is True
        )


def test_file_output_guard_detects_missing_temp_file(tmp_path):
    with override_settings(BASE_DIR=tmp_path):
        assert FileOutputGuard.exists("tmp/content-factory/audio/missing.mp3") is False
        assert (
            FileOutputGuard.exists_and_not_empty(
                "tmp/content-factory/audio/missing.mp3"
            )
            is False
        )


def test_file_output_guard_detects_empty_temp_file(tmp_path):
    file_path = tmp_path / "tmp" / "content-factory" / "audio" / "empty.mp3"
    file_path.parent.mkdir(parents=True)
    file_path.write_bytes(b"")

    with override_settings(BASE_DIR=tmp_path):
        assert FileOutputGuard.exists("tmp/content-factory/audio/empty.mp3") is True
        assert (
            FileOutputGuard.exists_and_not_empty(
                "tmp/content-factory/audio/empty.mp3"
            )
            is False
        )


def test_file_output_guard_raises_for_missing_temp_file(tmp_path):
    with override_settings(BASE_DIR=tmp_path):
        with pytest.raises(GeneratedFileMissingError):
            FileOutputGuard.assert_exists_and_not_empty(
                "tmp/content-factory/audio/missing.mp3",
                label="Audio",
            )


def test_file_output_guard_raises_for_empty_temp_file(tmp_path):
    file_path = tmp_path / "tmp" / "content-factory" / "audio" / "empty.mp3"
    file_path.parent.mkdir(parents=True)
    file_path.write_bytes(b"")

    with override_settings(BASE_DIR=tmp_path):
        with pytest.raises(GeneratedFileEmptyError):
            FileOutputGuard.assert_exists_and_not_empty(
                "tmp/content-factory/audio/empty.mp3",
                label="Audio",
            )