from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from apps.media.exceptions import FFmpegExecutionError
from apps.media.services.video_service import VideoService

pytestmark = pytest.mark.django_db


def test_build_final_audio_retries_once_on_transient_media_input_error(
        tmp_path,
        monkeypatch,
):
    intro_music_path = tmp_path / "intro.mp3"
    speech_audio_path = tmp_path / "speech.mp3"
    outro_music_path = tmp_path / "outro.mp3"
    output_path = tmp_path / "final_audio.mp3"

    intro_music_path.write_bytes(b"fake-intro-audio")
    speech_audio_path.write_bytes(b"fake-speech-audio")
    outro_music_path.write_bytes(b"fake-outro-audio")

    run_calls = []

    def fake_ensure_media_readable(path: Path, label: str) -> None:
        return None

    def fake_run(command, *, step: str = "media_command", **kwargs):
        run_calls.append(
            {
                "command": command,
                "step": step,
            }
        )

        if len(run_calls) == 1:
            raise FFmpegExecutionError(
                "Media command failed.",
                user_message="Video oluşturulamadı.",
                technical_message="Invalid data found when processing input",
                error_code="media_input_file_invalid",
                step="build_final_audio",
                metadata={
                    "returncode": 183,
                },
            )

        output_path.write_bytes(b"fake-final-audio")
        return SimpleNamespace(stdout="", stderr="", returncode=0)

    monkeypatch.setattr(
        VideoService,
        "_ensure_media_readable",
        classmethod(lambda cls, path, label: fake_ensure_media_readable(path, label)),
    )

    monkeypatch.setattr(
        VideoService,
        "_run",
        classmethod(lambda cls, command, **kwargs: fake_run(command, **kwargs)),
    )

    monkeypatch.setattr(
        "apps.media.services.video_service.time.sleep",
        lambda seconds: None,
    )

    VideoService._build_final_audio(
        intro_music_path=intro_music_path,
        speech_audio_path=speech_audio_path,
        outro_music_path=outro_music_path,
        output_path=output_path,
        intro_duration=5.0,
        outro_duration=6.0,
    )

    assert len(run_calls) == 2
    assert run_calls[0]["step"] == "build_final_audio"
    assert run_calls[1]["step"] == "build_final_audio"
    assert output_path.exists()


def test_build_final_audio_does_not_retry_on_non_retryable_error(
        tmp_path,
        monkeypatch,
):
    intro_music_path = tmp_path / "intro.mp3"
    speech_audio_path = tmp_path / "speech.mp3"
    outro_music_path = tmp_path / "outro.mp3"
    output_path = tmp_path / "final_audio.mp3"

    intro_music_path.write_bytes(b"fake-intro-audio")
    speech_audio_path.write_bytes(b"fake-speech-audio")
    outro_music_path.write_bytes(b"fake-outro-audio")

    run_calls = []

    def fake_ensure_media_readable(path: Path, label: str) -> None:
        return None

    def fake_run(command, *, step: str = "media_command", **kwargs):
        run_calls.append(
            {
                "command": command,
                "step": step,
            }
        )

        raise FFmpegExecutionError(
            "Media command failed.",
            user_message="Video oluşturulamadı.",
            technical_message="Permission denied",
            error_code="media_permission_denied",
            step="build_final_audio",
            metadata={
                "returncode": 1,
            },
        )

    monkeypatch.setattr(
        VideoService,
        "_ensure_media_readable",
        classmethod(lambda cls, path, label: fake_ensure_media_readable(path, label)),
    )

    monkeypatch.setattr(
        VideoService,
        "_run",
        classmethod(lambda cls, command, **kwargs: fake_run(command, **kwargs)),
    )

    monkeypatch.setattr(
        "apps.media.services.video_service.time.sleep",
        lambda seconds: None,
    )

    with pytest.raises(FFmpegExecutionError):
        VideoService._build_final_audio(
            intro_music_path=intro_music_path,
            speech_audio_path=speech_audio_path,
            outro_music_path=outro_music_path,
            output_path=output_path,
            intro_duration=5.0,
            outro_duration=6.0,
        )

    assert len(run_calls) == 1
