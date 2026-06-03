# apps/content/tests/factories.py

from apps.content.models import Content
from apps.learning.services.learning_data_service import LearningDataService
from apps.media.services.media_asset_service import MediaAssetService
from apps.publishing.services.export_metadata_service import ExportMetadataService
from apps.scripts.services.script_data_service import ScriptDataService


def create_content(
        *,
        title="Test Content",
        topic="Daily English",
        language="english",
        level="A2",
        duration_minutes=5,
        target_word_count=750,
        pipeline_type="manual_conversation",
        status="pending",
        error_message="",
        scene=None,
        dialogue=None,
        timeline=None,
        manual_conversation_payload=None,
        vocabulary=None,
        grammar_notes=None,
        useful_expressions=None,
        audio_path=None,
        subtitle_path=None,
        video_path=None,
        export_title=None,
        export_description=None,
        export_tags=None,
        created_by=None,
):
    content = Content.objects.create(
        title=title,
        topic=topic,
        language=language,
        level=level,
        duration_minutes=duration_minutes,
        target_word_count=target_word_count,
        pipeline_type=pipeline_type,
        status=status,
        error_message=error_message,
        created_by=created_by,
    )

    if any(
            value is not None
            for value in [
                scene,
                dialogue,
                timeline,
                manual_conversation_payload,
            ]
    ):
        ScriptDataService.update_for_content(
            content=content,
            scene=scene,
            dialogue=dialogue,
            timeline=timeline,
            manual_conversation_payload=manual_conversation_payload,
        )

    if any(
            value is not None
            for value in [
                vocabulary,
                grammar_notes,
                useful_expressions,
            ]
    ):
        LearningDataService.update_for_content(
            content=content,
            vocabulary=vocabulary,
            grammar_notes=grammar_notes,
            useful_expressions=useful_expressions,
        )

    if any(
            value is not None
            for value in [
                audio_path,
                subtitle_path,
                video_path,
            ]
    ):
        MediaAssetService.update_for_content(
            content=content,
            audio_path=audio_path,
            subtitle_path=subtitle_path,
            video_path=video_path,
        )

    if any(
            value is not None
            for value in [
                export_title,
                export_description,
                export_tags,
            ]
    ):
        ExportMetadataService.update_for_content(
            content=content,
            title=export_title or "",
            description=export_description or "",
            tags=export_tags or [],
        )

    return content
