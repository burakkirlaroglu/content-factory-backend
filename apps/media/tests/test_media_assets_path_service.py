from pathlib import Path

import pytest
from django.test import override_settings

from apps.media.services.media_asset_path_service import (
    MediaAssetPathMissingError,
    MediaAssetPathService,
)


def test_media_asset_path_service_creates_workdir(tmp_path):
    workdir = tmp_path / "workdir"

    with override_settings(MEDIA_WORKDIR=str(workdir)):
        result = MediaAssetPathService.get_workdir()

    assert result == workdir
    assert workdir.exists()
    assert workdir.is_dir()


def test_media_asset_path_service_returns_assets_root(tmp_path):
    assets_root = tmp_path / "assets" / "media"

    with override_settings(MEDIA_ASSETS_ROOT=str(assets_root)):
        result = MediaAssetPathService.get_assets_root()

    assert result == assets_root


def test_media_asset_path_service_asserts_existing_file(tmp_path):
    file_path = tmp_path / "music" / "intro.mp3"
    file_path.parent.mkdir(parents=True)
    file_path.write_bytes(b"fake-music")

    result = MediaAssetPathService.assert_file_exists(
        file_path,
        label="Intro music",
    )

    assert result == file_path


def test_media_asset_path_service_raises_for_missing_file(tmp_path):
    missing_file = tmp_path / "missing.mp3"

    with pytest.raises(MediaAssetPathMissingError):
        MediaAssetPathService.assert_file_exists(
            missing_file,
            label="Missing music",
        )


def test_media_asset_path_service_reads_configured_paths(tmp_path):
    background_video = tmp_path / "backgrounds" / "default.mp4"
    intro_music = tmp_path / "music" / "intro.mp3"
    outro_music = tmp_path / "music" / "outro.mp3"
    background_music = tmp_path / "music" / "background.mp3"

    with override_settings(
        MEDIA_BACKGROUND_VIDEO_PATH=str(background_video),
        MEDIA_INTRO_MUSIC_PATH=str(intro_music),
        MEDIA_OUTRO_MUSIC_PATH=str(outro_music),
        MEDIA_BACKGROUND_MUSIC_PATH=str(background_music),
    ):
        assert MediaAssetPathService.get_background_video_path() == background_video
        assert MediaAssetPathService.get_intro_music_path() == intro_music
        assert MediaAssetPathService.get_outro_music_path() == outro_music
        assert MediaAssetPathService.get_background_music_path() == background_music