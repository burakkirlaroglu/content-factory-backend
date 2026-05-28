# apps/media/tests/test_generated_media_storage_key_builder.py

from apps.media.storage.key_builder import GeneratedMediaStorageKeyBuilder


def test_content_audio_key():
    assert (
        GeneratedMediaStorageKeyBuilder.content_audio(content_id=12)
        == "contents/12/audio/audio.mp3"
    )


def test_content_subtitle_key():
    assert (
        GeneratedMediaStorageKeyBuilder.content_subtitle(content_id=12)
        == "contents/12/subtitles/subtitle.ass"
    )


def test_content_video_key():
    assert (
        GeneratedMediaStorageKeyBuilder.content_video(content_id=12)
        == "contents/12/videos/video.mp4"
    )


def test_short_audio_key():
    assert (
        GeneratedMediaStorageKeyBuilder.short_audio(short_id=5)
        == "shorts/5/audio/audio.mp3"
    )


def test_short_video_key():
    assert (
        GeneratedMediaStorageKeyBuilder.short_video(short_id=5)
        == "shorts/5/videos/video.mp4"
    )