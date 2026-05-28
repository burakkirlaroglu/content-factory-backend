# apps/media/tests/test_subtitle_service.py

from pathlib import Path

import pytest
from django.test import override_settings

from apps.content.models import Content
from apps.media.services.subtitle_service import SubtitleService
from apps.scripts.services.script_data_service import ScriptDataService


@pytest.mark.django_db
def test_subtitle_service_writes_to_media_workdir(tmp_path):
    content = Content.objects.create(
        title="Subtitle Service Test",
        topic="Testing subtitles",
        language="english",
        level="A2",
        duration_minutes=1,
        target_word_count=100,
        pipeline_type="manual_conversation",
        status="audio_generated",
    )

    ScriptDataService.update_for_content(
        content=content,
        scene="Podcast studio",
        dialogue=[
            {
                "speaker": "Olivia",
                "text": "Hello William, this is a subtitle test.",
                "emotion": "friendly",
                "pause_after_seconds": 0.3,
            }
        ],
        timeline=[
            {
                "speaker": "Olivia",
                "text": "Hello William, this is a subtitle test.",
                "start": 0.0,
                "end": 2.5,
                "duration": 2.5,
                "pause_after_seconds": 0.3,
            }
        ],
    )

    with override_settings(MEDIA_WORKDIR=str(tmp_path)):
        result = SubtitleService.generate(content)

    result_path = Path(result)

    assert result_path == tmp_path / "contents" / str(content.id) / "subtitle.ass"
    assert result_path.exists()

    content_text = result_path.read_text(encoding="utf-8")

    assert "[Script Info]" in content_text
    assert "[Events]" in content_text
    assert "Subtitle Service Test" in content_text
    assert "Hello William" in content_text


@pytest.mark.django_db
def test_subtitle_service_requires_timeline():
    content = Content.objects.create(
        title="Subtitle Missing Timeline Test",
        topic="Testing subtitles",
        language="english",
        level="A2",
        duration_minutes=1,
        target_word_count=100,
        pipeline_type="manual_conversation",
        status="audio_generated",
    )

    ScriptDataService.update_for_content(
        content=content,
        scene="Podcast studio",
        dialogue=[],
        timeline=[],
    )

    with pytest.raises(ValueError, match="timeline is empty"):
        SubtitleService.generate(content)