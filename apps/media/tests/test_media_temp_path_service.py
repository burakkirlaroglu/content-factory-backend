# apps/media/tests/test_media_temp_path_service.py

from django.test import override_settings

from apps.media.services.media_temp_path_service import MediaTempPathService


def test_content_temp_paths_are_built_under_media_workdir(tmp_path):
    with override_settings(MEDIA_WORKDIR=str(tmp_path)):
        audio_path = MediaTempPathService.content_audio_path(content_id=12)
        subtitle_path = MediaTempPathService.content_subtitle_path(content_id=12)
        video_path = MediaTempPathService.content_video_path(content_id=12)

    assert audio_path == tmp_path / "contents" / "12" / "audio.mp3"
    assert subtitle_path == tmp_path / "contents" / "12" / "subtitle.ass"
    assert video_path == tmp_path / "contents" / "12" / "video.mp4"

    assert audio_path.parent.exists()
    assert audio_path.parent.is_dir()


def test_short_temp_paths_are_built_under_media_workdir(tmp_path):
    with override_settings(MEDIA_WORKDIR=str(tmp_path)):
        audio_path = MediaTempPathService.short_audio_path(short_id=5)
        video_path = MediaTempPathService.short_video_path(short_id=5)

    assert audio_path == tmp_path / "shorts" / "5" / "audio.mp3"
    assert video_path == tmp_path / "shorts" / "5" / "video.mp4"

    assert audio_path.parent.exists()
    assert audio_path.parent.is_dir()


def test_remove_file_if_exists_removes_existing_file(tmp_path):
    file_path = tmp_path / "video.mp4"
    file_path.write_bytes(b"fake-video")

    MediaTempPathService.remove_file_if_exists(file_path)

    assert not file_path.exists()


def test_remove_file_if_exists_ignores_missing_file(tmp_path):
    file_path = tmp_path / "missing.mp4"

    MediaTempPathService.remove_file_if_exists(file_path)

    assert not file_path.exists()


def test_cleanup_directory_if_empty_removes_empty_directory(tmp_path):
    directory = tmp_path / "empty"
    directory.mkdir()

    MediaTempPathService.cleanup_directory_if_empty(directory)

    assert not directory.exists()


def test_cleanup_directory_if_empty_keeps_non_empty_directory(tmp_path):
    directory = tmp_path / "not-empty"
    directory.mkdir()

    file_path = directory / "file.txt"
    file_path.write_text("data", encoding="utf-8")

    MediaTempPathService.cleanup_directory_if_empty(directory)

    assert directory.exists()
    assert file_path.exists()