# apps/media/tests/test_audio_service_tts_mode.py

from pathlib import Path
from unittest.mock import patch

import pytest
from django.test import override_settings

from apps.content.models import Content
from apps.media.services.audio_service import AudioService
from apps.scripts.services.script_data_service import ScriptDataService
from apps.settings.registry import AppSettingKeys, TTSMode
from apps.settings.services import AppSettingService


DIALOGUE = [
    {
        "speaker": "Olivia",
        "text": "Hello William, today we are testing the silent audio pipeline.",
        "emotion": "friendly",
        "pause_after_seconds": 0.3,
    }
]


def make_content():
    content = Content.objects.create(
        title="Audio Service Test",
        topic="Silent audio pipeline",
        language="english",
        level="A2",
        duration_minutes=1,
        target_word_count=100,
        pipeline_type="manual_conversation",
        status="dialogue_generated",
    )

    ScriptDataService.update_for_content(
        content=content,
        scene="Podcast studio",
        dialogue=DIALOGUE,
    )

    return content


def get_timeline(content):
    content.refresh_from_db()

    script_payload = ScriptDataService.get_payload_for_content(content)
    return script_payload["timeline"]


def assert_audio_result_path(result, tmp_path, content):
    result_path = Path(result)

    assert result_path == tmp_path / "contents" / str(content.id) / "audio.mp3"
    assert result_path.parent.exists()
    assert result_path.parent.name == str(content.id)


@pytest.mark.django_db
def test_audio_service_uses_silent_audio_when_tts_mode_is_silent(tmp_path):
    AppSettingService.set_value(
        key=AppSettingKeys.TTS_MODE,
        value=TTSMode.SILENT,
    )

    content = make_content()

    with override_settings(MEDIA_WORKDIR=str(tmp_path)):
        with patch.object(AudioService, "_get_voice_id") as get_voice_id_mock, \
                patch.object(AudioService, "_generate_silent_segment_audio") as silent_mock, \
                patch.object(AudioService, "_generate_segment_audio") as real_mock, \
                patch.object(AudioService, "_convert_to_wav") as convert_to_wav_mock, \
                patch.object(AudioService, "_generate_silence_wav") as generate_silence_mock, \
                patch.object(AudioService, "_get_audio_duration") as duration_mock, \
                patch.object(AudioService, "_merge_wav_files") as merge_mock, \
                patch.object(AudioService, "_convert_wav_to_mp3") as convert_mp3_mock:
            duration_mock.side_effect = [
                2.5,
                0.3,
            ]

            result = AudioService.generate(content)

    get_voice_id_mock.assert_not_called()
    silent_mock.assert_called_once()
    real_mock.assert_not_called()

    convert_to_wav_mock.assert_called_once()
    generate_silence_mock.assert_called_once()
    merge_mock.assert_called_once()
    convert_mp3_mock.assert_called_once()

    assert_audio_result_path(result, tmp_path, content)

    timeline = get_timeline(content)

    assert timeline == [
        {
            "speaker": "Olivia",
            "text": "Hello William, today we are testing the silent audio pipeline.",
            "start": 0.0,
            "end": 2.5,
            "duration": 2.5,
            "pause_after_seconds": 0.3,
        }
    ]


@pytest.mark.django_db
def test_audio_service_uses_real_audio_when_tts_mode_is_real(tmp_path):
    AppSettingService.set_value(
        key=AppSettingKeys.TTS_MODE,
        value=TTSMode.REAL,
    )

    content = make_content()

    with override_settings(MEDIA_WORKDIR=str(tmp_path)):
        with patch.object(AudioService, "_get_voice_id", return_value="voice-id-123") as get_voice_id_mock, \
                patch.object(AudioService, "_generate_silent_segment_audio") as silent_mock, \
                patch.object(AudioService, "_generate_segment_audio") as real_mock, \
                patch.object(AudioService, "_convert_to_wav") as convert_to_wav_mock, \
                patch.object(AudioService, "_generate_silence_wav") as generate_silence_mock, \
                patch.object(AudioService, "_get_audio_duration") as duration_mock, \
                patch.object(AudioService, "_merge_wav_files") as merge_mock, \
                patch.object(AudioService, "_convert_wav_to_mp3") as convert_mp3_mock:
            duration_mock.side_effect = [
                2.5,
                0.3,
            ]

            result = AudioService.generate(content)

    get_voice_id_mock.assert_called_once_with("Olivia")
    real_mock.assert_called_once()
    silent_mock.assert_not_called()

    convert_to_wav_mock.assert_called_once()
    generate_silence_mock.assert_called_once()
    merge_mock.assert_called_once()
    convert_mp3_mock.assert_called_once()

    assert_audio_result_path(result, tmp_path, content)

    timeline = get_timeline(content)

    assert timeline[0]["start"] == 0.0
    assert timeline[0]["end"] == 2.5
    assert timeline[0]["duration"] == 2.5
    assert timeline[0]["pause_after_seconds"] == 0.3


def test_estimate_silent_segment_duration_returns_minimum_for_empty_text():
    duration = AudioService._estimate_silent_segment_duration(
        text="",
        emotion="neutral",
    )

    assert duration == AudioService.SILENT_MIN_SEGMENT_DURATION_SECONDS


def test_estimate_silent_segment_duration_changes_by_emotion():
    text = "This is a longer sentence that should produce different silent durations."

    excited_duration = AudioService._estimate_silent_segment_duration(
        text=text,
        emotion="excited",
    )

    thoughtful_duration = AudioService._estimate_silent_segment_duration(
        text=text,
        emotion="thoughtful",
    )

    assert excited_duration < thoughtful_duration


@pytest.mark.django_db
def test_silent_mode_does_not_call_elevenlabs_api(tmp_path):
    AppSettingService.set_value(
        key=AppSettingKeys.TTS_MODE,
        value=TTSMode.SILENT,
    )

    content = make_content()

    with override_settings(MEDIA_WORKDIR=str(tmp_path)):
        with patch("apps.media.services.audio_service.requests.post") as requests_post_mock, \
                patch.object(AudioService, "_generate_silent_segment_audio") as silent_mock, \
                patch.object(AudioService, "_convert_to_wav"), \
                patch.object(AudioService, "_generate_silence_wav"), \
                patch.object(AudioService, "_get_audio_duration") as duration_mock, \
                patch.object(AudioService, "_merge_wav_files"), \
                patch.object(AudioService, "_convert_wav_to_mp3"):
            duration_mock.side_effect = [
                2.5,
                0.3,
            ]

            result = AudioService.generate(content)

    silent_mock.assert_called_once()
    requests_post_mock.assert_not_called()

    assert_audio_result_path(result, tmp_path, content)