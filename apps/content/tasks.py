# apps/content/tasks.py

import logging

from django.db import transaction

from apps.content.constants import ContentStatus, PipelineStep
from apps.content.models import Content
from apps.content.services.status_service import ContentStatusService
from apps.media.exceptions import MediaError
from apps.media.services.audio_service import AudioService
from apps.media.services.file_output_guard import FileOutputGuard
from apps.media.services.media_asset_service import MediaAssetService
from apps.media.services.media_temp_path_service import MediaTempPathService
from apps.media.services.subtitle_service import SubtitleService
from apps.media.services.video_service import VideoService
from apps.media.storage.key_builder import GeneratedMediaStorageKeyBuilder
from apps.media.storage.service import GeneratedMediaStorageService
from apps.notifications.services.content_pipeline_notification_service import ContentPipelineNotificationService
from apps.pipelines.services.pipeline_event_service import PipelineEventService
from apps.pipelines.services.pipeline_state_service import PipelineStateService
from apps.publishing.services.metadata_service import MetadataService
from apps.publishing.services.publication_service import YouTubePublicationService
from apps.scripts.services.dialogue_service import DialogueService
from apps.scripts.services.manual_conversation_service import (
    ManualConversationService,
    ManualConversationValidationError,
)
from apps.scripts.services.script_data_service import ScriptDataService
from apps.scripts.services.timeline_service import TimelineService
from config.celery_task_decorators import (
    audio_task,
    default_task,
    llm_task,
    video_task,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------
# Quality Gate Settings
# ---------------------------------------------------------------------

MIN_WORD_RATIO_FOR_TTS = 0.75
MIN_ESTIMATED_MINUTE_RATIO_FOR_TTS = 0.65
MAX_WARNING_SECTIONS_FOR_TTS = 1
MIN_REVIEW_SCORE_FOR_TTS = 7


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------

def add_pipeline_event(
        content_id: int,
        status: str,
        message: str | None = None,
        metadata: dict | None = None,
):
    PipelineEventService.create(
        content_id=content_id,
        status=status,
        message=message,
        metadata=metadata,
    )


def get_content(content_id: int) -> Content:
    return Content.objects.get(id=content_id)


def get_media_payload(content: Content) -> dict:
    return MediaAssetService.get_payload_for_content(content)


def get_script_payload(content: Content) -> dict:
    return ScriptDataService.get_payload_for_content(content)


def get_task_id(task) -> str | None:
    return getattr(getattr(task, "request", None), "id", None)


def log_task_started(task_name: str, content_id: int, task_id: str | None):
    logger.info(
        "Task started task=%s task_id=%s content_id=%s",
        task_name,
        task_id,
        content_id,
    )


def log_task_completed(
        task_name: str,
        content_id: int,
        task_id: str | None,
        **metadata,
):
    logger.info(
        "Task completed task=%s task_id=%s content_id=%s metadata=%s",
        task_name,
        task_id,
        content_id,
        metadata,
    )


def estimate_dialogue_word_count(content: Content) -> int:
    script_payload = get_script_payload(content)

    return sum(
        len((item.get("text") or "").split())
        for item in (script_payload["dialogue"] or [])
        if isinstance(item, dict)
    )


def estimate_dialogue_minutes(content: Content) -> float:
    word_count = estimate_dialogue_word_count(content)

    if word_count <= 0:
        return 0.0

    return round(word_count / 150, 2)


def get_script_quality_report(content: Content) -> dict:
    script_payload = get_script_payload(content)

    word_count = estimate_dialogue_word_count(content)
    target_word_count = int(content.target_word_count or 0)

    word_ratio = 0.0
    if target_word_count > 0:
        word_ratio = round(word_count / target_word_count, 3)

    estimated_minutes = estimate_dialogue_minutes(content)
    duration_minutes = int(content.duration_minutes or 0)

    estimated_minute_ratio = 0.0
    if duration_minutes > 0:
        estimated_minute_ratio = round(estimated_minutes / duration_minutes, 3)

    sections = list(content.sections.all())

    total_sections = len(sections)

    warning_sections = [
        section
        for section in sections
        if section.status == "ready_with_warnings"
           or section.review_passes is False
    ]

    failed_sections = [
        section
        for section in sections
        if section.status == "failed"
    ]

    low_score_sections = [
        section
        for section in sections
        if int(section.review_score or 0) < MIN_REVIEW_SCORE_FOR_TTS
    ]

    problems = []

    if not script_payload["dialogue"]:
        problems.append("Dialogue is empty.")

    if target_word_count > 0 and word_ratio < MIN_WORD_RATIO_FOR_TTS:
        problems.append(
            (
                "Dialogue is too short for TTS. "
                f"word_count={word_count}, target_word_count={target_word_count}, "
                f"ratio={word_ratio}, required_ratio={MIN_WORD_RATIO_FOR_TTS}"
            )
        )

    if duration_minutes > 0 and estimated_minute_ratio < MIN_ESTIMATED_MINUTE_RATIO_FOR_TTS:
        problems.append(
            (
                "Estimated duration is too short. "
                f"estimated_minutes={estimated_minutes}, duration_minutes={duration_minutes}, "
                f"ratio={estimated_minute_ratio}, "
                f"required_ratio={MIN_ESTIMATED_MINUTE_RATIO_FOR_TTS}"
            )
        )

    if len(warning_sections) > MAX_WARNING_SECTIONS_FOR_TTS:
        problems.append(
            (
                "Too many sections have quality warnings. "
                f"warning_sections={len(warning_sections)}, "
                f"max_allowed={MAX_WARNING_SECTIONS_FOR_TTS}"
            )
        )

    if failed_sections:
        problems.append(
            f"Some sections failed: {[section.index for section in failed_sections]}"
        )

    if total_sections > 0 and low_score_sections:
        problems.append(
            (
                "Some sections have low review scores: "
                f"{[(section.index, section.review_score) for section in low_score_sections]}"
            )
        )

    return {
        "passes": len(problems) == 0,
        "problems": problems,
        "word_count": word_count,
        "target_word_count": target_word_count,
        "word_ratio": word_ratio,
        "estimated_minutes": estimated_minutes,
        "duration_minutes": duration_minutes,
        "estimated_minute_ratio": estimated_minute_ratio,
        "total_sections": total_sections,
        "warning_section_count": len(warning_sections),
        "failed_section_count": len(failed_sections),
        "low_score_section_count": len(low_score_sections) if total_sections > 0 else 0,
        "warning_sections": [
            {
                "id": section.id,
                "index": section.index,
                "name": section.name,
                "status": section.status,
                "review_score": section.review_score,
                "review_passes": section.review_passes,
            }
            for section in warning_sections
        ],
        "failed_sections": [
            {
                "id": section.id,
                "index": section.index,
                "name": section.name,
                "status": section.status,
                "review_score": section.review_score,
                "review_passes": section.review_passes,
            }
            for section in failed_sections
        ],
        "low_score_sections": [
            {
                "id": section.id,
                "index": section.index,
                "name": section.name,
                "status": section.status,
                "review_score": section.review_score,
                "review_passes": section.review_passes,
            }
            for section in low_score_sections
        ] if total_sections > 0 else [],
        "thresholds": {
            "min_word_ratio_for_tts": MIN_WORD_RATIO_FOR_TTS,
            "min_estimated_minute_ratio_for_tts": MIN_ESTIMATED_MINUTE_RATIO_FOR_TTS,
            "max_warning_sections_for_tts": MAX_WARNING_SECTIONS_FOR_TTS,
            "min_review_score_for_tts": MIN_REVIEW_SCORE_FOR_TTS,
        },
    }


def schedule_continue_pipeline(content_id: int) -> None:
    from apps.pipelines.tasks import continue_pipeline

    continue_pipeline.delay(content_id)


def media_file_exists(path: str | None) -> bool:
    return FileOutputGuard.exists_and_not_empty(path)


def add_missing_file_event(
        *,
        content_id: int,
        status: str,
        label: str,
        path: str | None,
):
    add_pipeline_event(
        content_id=content_id,
        status=status,
        message=(
            f"{label} path exists in DB but the physical file is missing or empty. "
            f"Regenerating {label.lower()}."
        ),
        metadata={
            "path": path,
        },
    )


def get_public_error_message(exc: Exception) -> str:
    if isinstance(exc, MediaError):
        return exc.user_message

    return str(exc)


def get_error_event_metadata(exc: Exception, *, task_id: str | None = None) -> dict:
    metadata = {
        "task_id": task_id,
    }

    if isinstance(exc, MediaError):
        metadata.update(exc.to_event_metadata())
        return metadata

    metadata.update(
        {
            "error_type": exc.__class__.__name__,
            "technical_message": str(exc),
        }
    )
    return metadata


# ---------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------

@llm_task(bind=True)
def generate_dialogue(self, content_id: int):
    task_id = get_task_id(self)
    task_name = "generate_dialogue"
    log_task_started(task_name, content_id, task_id)

    try:
        content = get_content(content_id)

        result = DialogueService.generate(content)

        log_task_completed(
            task_name,
            content_id,
            task_id,
            dialogue_items=len(result.get("dialogue", [])),
        )

        schedule_continue_pipeline(content_id)

        return content_id

    except Exception as exc:
        ContentStatusService.set_failed(content_id, str(exc))
        logger.exception(
            "Task failed task=%s task_id=%s content_id=%s",
            task_name,
            task_id,
            content_id,
        )
        raise


@default_task(bind=True)
def apply_manual_conversation(self, content_id: int, payload: dict):
    task_id = get_task_id(self)
    task_name = "apply_manual_conversation"
    log_task_started(task_name, content_id, task_id)

    try:
        with transaction.atomic():
            content = Content.objects.select_for_update().get(id=content_id)

            if content.pipeline_type != "manual_conversation":
                raise ValueError(
                    "This content is not configured for manual_conversation pipeline."
                )

            content.status = "manual_conversation_validating"
            content.error_message = None
            content.save(
                update_fields=[
                    "status",
                    "error_message",
                    "updated_at",
                ]
            )

            add_pipeline_event(
                content_id=content.id,
                status="manual_conversation_validating",
                message="Manual conversation validation started.",
                metadata={
                    "task_id": task_id,
                },
            )

            ManualConversationService.apply_to_content(
                content=content,
                payload=payload,
            )

        add_pipeline_event(
            content_id=content_id,
            status="manual_conversation_ready",
            message="Manual conversation validated and saved.",
            metadata={
                "dialogue_items": len(payload.get("dialogue") or []),
                "task_id": task_id,
            },
        )

        log_task_completed(
            task_name,
            content_id,
            task_id,
            dialogue_items=len(payload.get("dialogue") or []),
        )

        return content_id

    except ManualConversationValidationError as exc:
        ContentStatusService.set_failed(content_id, str(exc))

        add_pipeline_event(
            content_id=content_id,
            status="manual_conversation_failed",
            message=str(exc),
            metadata={
                "task_id": task_id,
            },
        )

        logger.exception(
            "Manual conversation validation failed task=%s task_id=%s content_id=%s",
            task_name,
            task_id,
            content_id,
        )
        raise

    except Exception as exc:
        ContentStatusService.set_failed(content_id, str(exc))

        add_pipeline_event(
            content_id=content_id,
            status="manual_conversation_failed",
            message=str(exc),
            metadata={
                "task_id": task_id,
            },
        )

        logger.exception(
            "Manual conversation apply failed task=%s task_id=%s content_id=%s",
            task_name,
            task_id,
            content_id,
        )
        raise


@default_task(bind=True)
def validate_script_quality(self, content_id: int):
    task_id = get_task_id(self)
    task_name = "validate_script_quality"
    log_task_started(task_name, content_id, task_id)

    try:
        content = (
            Content.objects
            .prefetch_related("sections")
            .get(id=content_id)
        )

        report = get_script_quality_report(content)

        add_pipeline_event(
            content_id=content_id,
            status=ContentStatus.SCRIPT_QUALITY_CHECKED,
            message="Script quality gate completed.",
            metadata={
                **report,
                "task_id": task_id,
            },
        )

        if not report["passes"]:
            PipelineStateService.mark_script_quality_failed(
                content=content,
                report=report,
            )

            ContentPipelineNotificationService.notify_pipeline_failed(
                content,
                error_message=str(report["problems"]),
            )

            logger.warning(
                (
                    "Script quality failed task=%s task_id=%s content_id=%s "
                    "problems=%s"
                ),
                task_name,
                task_id,
                content_id,
                report.get("problems", []),
            )

            return content_id

        PipelineStateService.mark_script_quality_passed(
            content=content,
            metadata=report,
        )

        log_task_completed(
            task_name,
            content_id,
            task_id,
            word_count=report.get("word_count"),
            estimated_minutes=report.get("estimated_minutes"),
        )

        schedule_continue_pipeline(content_id)

        return content_id

    except Exception as exc:
        content = get_content(content_id)

        PipelineStateService.mark_failed(
            content=content,
            step=PipelineStep.VALIDATE_SCRIPT_QUALITY,
            error_message=str(exc),
        )

        logger.exception(
            "Task failed task=%s task_id=%s content_id=%s",
            task_name,
            task_id,
            content_id,
        )
        raise


@default_task(bind=True)
def generate_timeline(self, content_id: int):
    task_id = get_task_id(self)
    task_name = "generate_timeline"
    log_task_started(task_name, content_id, task_id)

    try:
        content = get_content(content_id)
        script_payload = get_script_payload(content)

        if script_payload["timeline"]:
            add_pipeline_event(
                content_id=content_id,
                status="timeline_skipped",
                message="Timeline already exists. Skipping timeline generation.",
                metadata={
                    "timeline_items": len(script_payload["timeline"]),
                    "task_id": task_id,
                },
            )

            logger.info(
                "Task skipped task=%s task_id=%s content_id=%s reason=timeline_exists",
                task_name,
                task_id,
                content_id,
            )

            schedule_continue_pipeline(content_id)
            return content_id

        dialogue = script_payload["dialogue"]

        if not dialogue:
            raise ValueError("Cannot generate timeline because dialogue is empty.")

        add_pipeline_event(
            content_id=content_id,
            status=ContentStatus.TIMELINE_GENERATING,
            message="Timeline generation started.",
            metadata={
                "task_id": task_id,
            },
        )

        timeline = TimelineService.build(dialogue)

        ScriptDataService.update_for_content(
            content=content,
            timeline=timeline,
        )

        PipelineStateService.mark_completed(
            content=content,
            step=PipelineStep.GENERATE_TIMELINE,
            status=ContentStatus.TIMELINE_GENERATED,
            message="Timeline generated successfully.",
            metadata={
                "timeline_items": len(timeline or []),
                "task_id": task_id,
            },
        )

        log_task_completed(
            task_name,
            content_id,
            task_id,
            timeline_items=len(timeline or []),
        )

        schedule_continue_pipeline(content_id)

        return content_id

    except Exception as exc:
        content = get_content(content_id)

        PipelineStateService.mark_failed(
            content=content,
            step=PipelineStep.GENERATE_TIMELINE,
            error_message=str(exc),
        )

        logger.exception(
            "Task failed task=%s task_id=%s content_id=%s",
            task_name,
            task_id,
            content_id,
        )
        raise


@audio_task(bind=True)
def generate_audio(self, content_id: int):
    task_id = get_task_id(self)
    task_name = "generate_audio"
    log_task_started(task_name, content_id, task_id)

    temp_audio_path = None

    try:
        content = get_content(content_id)
        state = PipelineStateService.get_or_create_for_content(content)
        script_payload = get_script_payload(content)
        media_payload = get_media_payload(content)

        existing_audio_key = media_payload.get("audio_path")

        if existing_audio_key and GeneratedMediaStorageService.exists(
                key=existing_audio_key,
        ):
            add_pipeline_event(
                content_id=content_id,
                status="audio_skipped",
                message="Audio object already exists in storage. Skipping audio generation.",
                metadata={
                    "audio_key": existing_audio_key,
                    "task_id": task_id,
                },
            )

            logger.info(
                (
                    "Task skipped task=%s task_id=%s content_id=%s "
                    "reason=audio_exists audio_key=%s"
                ),
                task_name,
                task_id,
                content_id,
                existing_audio_key,
            )

            schedule_continue_pipeline(content_id)
            return content_id

        if existing_audio_key and not GeneratedMediaStorageService.exists(
                key=existing_audio_key,
        ):
            add_pipeline_event(
                content_id=content_id,
                status="audio_missing_storage_object",
                message=(
                    "Audio key exists in DB but the object is missing from storage. "
                    "Regenerating audio."
                ),
                metadata={
                    "audio_key": existing_audio_key,
                    "task_id": task_id,
                },
            )

        if not state.audio_approved:
            PipelineStateService.mark_waiting_audio_approval(content)

            logger.info(
                "Task paused task=%s task_id=%s content_id=%s reason=audio_not_approved",
                task_name,
                task_id,
                content_id,
            )

            return content_id

        if not script_payload["dialogue"]:
            raise ValueError("Cannot generate audio because dialogue is empty.")

        add_pipeline_event(
            content_id=content_id,
            status=ContentStatus.AUDIO_GENERATING,
            message="Audio generation started.",
            metadata={
                "task_id": task_id,
            },
        )

        temp_audio_path = AudioService.generate(content)

        FileOutputGuard.assert_exists_and_not_empty(
            temp_audio_path,
            label="Generated temporary audio",
        )

        audio_key = GeneratedMediaStorageKeyBuilder.content_audio(content.id)

        GeneratedMediaStorageService.upload_file(
            local_path=temp_audio_path,
            key=audio_key,
            content_type="audio/mpeg",
        )

        if not GeneratedMediaStorageService.exists(key=audio_key):
            raise ValueError(
                f"Uploaded audio object does not exist in storage. key={audio_key}"
            )

        media_asset = MediaAssetService.update_for_content(
            content=content,
            audio_path=audio_key,
        )

        PipelineStateService.mark_completed(
            content=content,
            step=PipelineStep.GENERATE_AUDIO,
            status=ContentStatus.AUDIO_GENERATED,
            message="Audio generated and stored successfully.",
            metadata={
                "audio_key": media_asset.audio_path,
                "task_id": task_id,
            },
        )

        log_task_completed(
            task_name,
            content_id,
            task_id,
            audio_key=media_asset.audio_path,
        )

        schedule_continue_pipeline(content_id)

        return content_id

    except Exception as exc:
        content = get_content(content_id)

        PipelineStateService.mark_failed(
            content=content,
            step=PipelineStep.GENERATE_AUDIO,
            error_message=str(exc),
            public_status=ContentStatus.AUDIO_FAILED,
        )

        logger.exception(
            "Task failed task=%s task_id=%s content_id=%s",
            task_name,
            task_id,
            content_id,
        )
        raise

    finally:
        if temp_audio_path:
            MediaTempPathService.remove_file_if_exists(temp_audio_path)


@video_task(bind=True)
def generate_subtitle(self, content_id: int):
    task_id = get_task_id(self)
    task_name = "generate_subtitle"
    log_task_started(task_name, content_id, task_id)

    temp_subtitle_path = None

    try:
        content = get_content(content_id)
        media_payload = get_media_payload(content)
        script_payload = get_script_payload(content)

        existing_subtitle_key = media_payload.get("subtitle_path")

        if existing_subtitle_key and GeneratedMediaStorageService.exists(
                key=existing_subtitle_key,
        ):
            add_pipeline_event(
                content_id=content_id,
                status="subtitle_skipped",
                message=(
                    "Subtitle object already exists in storage. "
                    "Skipping subtitle generation."
                ),
                metadata={
                    "subtitle_key": existing_subtitle_key,
                    "task_id": task_id,
                },
            )

            logger.info(
                (
                    "Task skipped task=%s task_id=%s content_id=%s "
                    "reason=subtitle_exists subtitle_key=%s"
                ),
                task_name,
                task_id,
                content_id,
                existing_subtitle_key,
            )

            schedule_continue_pipeline(content_id)
            return content_id

        if existing_subtitle_key and not GeneratedMediaStorageService.exists(
                key=existing_subtitle_key,
        ):
            add_pipeline_event(
                content_id=content_id,
                status="subtitle_missing_storage_object",
                message=(
                    "Subtitle key exists in DB but the object is missing from storage. "
                    "Regenerating subtitle."
                ),
                metadata={
                    "subtitle_key": existing_subtitle_key,
                    "task_id": task_id,
                },
            )

        audio_key = media_payload.get("audio_path")

        if not audio_key:
            raise ValueError("Cannot generate subtitle because audio_path is empty.")

        if not GeneratedMediaStorageService.exists(key=audio_key):
            raise ValueError(
                f"Cannot generate subtitle because audio object is missing. "
                f"audio_key={audio_key}"
            )

        if not script_payload["timeline"]:
            raise ValueError("Cannot generate subtitle because timeline is empty.")

        add_pipeline_event(
            content_id=content_id,
            status=ContentStatus.SUBTITLE_GENERATING,
            message="Subtitle generation started.",
            metadata={
                "audio_key": audio_key,
                "task_id": task_id,
            },
        )

        temp_subtitle_path = SubtitleService.generate(content)

        FileOutputGuard.assert_exists_and_not_empty(
            temp_subtitle_path,
            label="Generated temporary subtitle",
        )

        subtitle_key = GeneratedMediaStorageKeyBuilder.content_subtitle(content.id)

        GeneratedMediaStorageService.upload_file(
            local_path=temp_subtitle_path,
            key=subtitle_key,
            content_type="text/plain",
        )

        if not GeneratedMediaStorageService.exists(key=subtitle_key):
            raise ValueError(
                f"Uploaded subtitle object does not exist in storage. "
                f"key={subtitle_key}"
            )

        media_asset = MediaAssetService.update_for_content(
            content=content,
            subtitle_path=subtitle_key,
        )

        PipelineStateService.mark_completed(
            content=content,
            step=PipelineStep.GENERATE_SUBTITLE,
            status=ContentStatus.SUBTITLE_GENERATED,
            message="Subtitle generated and stored successfully.",
            metadata={
                "subtitle_key": media_asset.subtitle_path,
                "task_id": task_id,
            },
        )

        log_task_completed(
            task_name,
            content_id,
            task_id,
            subtitle_key=media_asset.subtitle_path,
        )

        schedule_continue_pipeline(content_id)

        return content_id

    except Exception as exc:
        content = get_content(content_id)

        PipelineStateService.mark_failed(
            content=content,
            step=PipelineStep.GENERATE_SUBTITLE,
            error_message=str(exc),
        )

        logger.exception(
            "Task failed task=%s task_id=%s content_id=%s",
            task_name,
            task_id,
            content_id,
        )
        raise

    finally:
        if temp_subtitle_path:
            MediaTempPathService.remove_file_if_exists(temp_subtitle_path)


@video_task(bind=True)
def render_video(self, content_id: int):
    task_id = get_task_id(self)
    task_name = "render_video"
    log_task_started(task_name, content_id, task_id)

    temp_audio_path = None
    temp_subtitle_path = None
    temp_video_path = None

    try:
        content = get_content(content_id)
        media_payload = get_media_payload(content)

        existing_video_key = media_payload.get("video_path")

        if existing_video_key and GeneratedMediaStorageService.exists(
                key=existing_video_key,
        ):
            add_pipeline_event(
                content_id=content_id,
                status="video_skipped",
                message="Video object already exists in storage. Skipping video render.",
                metadata={
                    "video_key": existing_video_key,
                    "task_id": task_id,
                },
            )

            logger.info(
                (
                    "Task skipped task=%s task_id=%s content_id=%s "
                    "reason=video_exists video_key=%s"
                ),
                task_name,
                task_id,
                content_id,
                existing_video_key,
            )

            schedule_continue_pipeline(content_id)
            return content_id

        if existing_video_key and not GeneratedMediaStorageService.exists(
                key=existing_video_key,
        ):
            add_pipeline_event(
                content_id=content_id,
                status="video_missing_storage_object",
                message=(
                    "Video key exists in DB but the object is missing from storage. "
                    "Regenerating video."
                ),
                metadata={
                    "video_key": existing_video_key,
                    "task_id": task_id,
                },
            )

        audio_key = media_payload.get("audio_path")
        subtitle_key = media_payload.get("subtitle_path")

        if not audio_key:
            raise ValueError("Cannot render video because audio_path is empty.")

        if not subtitle_key:
            raise ValueError("Cannot render video because subtitle_path is empty.")

        if not GeneratedMediaStorageService.exists(key=audio_key):
            raise ValueError(
                f"Cannot render video because audio object is missing. "
                f"audio_key={audio_key}"
            )

        if not GeneratedMediaStorageService.exists(key=subtitle_key):
            raise ValueError(
                f"Cannot render video because subtitle object is missing. "
                f"subtitle_key={subtitle_key}"
            )

        temp_audio_path = MediaTempPathService.content_audio_path(content.id)
        temp_subtitle_path = MediaTempPathService.content_subtitle_path(content.id)

        GeneratedMediaStorageService.download_file(
            key=audio_key,
            destination_path=temp_audio_path,
        )
        GeneratedMediaStorageService.download_file(
            key=subtitle_key,
            destination_path=temp_subtitle_path,
        )

        FileOutputGuard.assert_exists_and_not_empty(
            temp_audio_path,
            label="Temporary audio required for video render",
        )
        FileOutputGuard.assert_exists_and_not_empty(
            temp_subtitle_path,
            label="Temporary subtitle required for video render",
        )

        add_pipeline_event(
            content_id=content_id,
            status=ContentStatus.VIDEO_RENDERING,
            message="Video rendering started.",
            metadata={
                "audio_key": audio_key,
                "subtitle_key": subtitle_key,
                "task_id": task_id,
            },
        )

        temp_video_path = VideoService.render(
            content,
            speech_audio_path=temp_audio_path,
            subtitle_path=temp_subtitle_path,
        )

        FileOutputGuard.assert_exists_and_not_empty(
            temp_video_path,
            label="Generated temporary video",
        )

        video_key = GeneratedMediaStorageKeyBuilder.content_video(content.id)

        GeneratedMediaStorageService.upload_file(
            local_path=temp_video_path,
            key=video_key,
            content_type="video/mp4",
        )

        if not GeneratedMediaStorageService.exists(key=video_key):
            raise ValueError(
                f"Uploaded video object does not exist in storage. key={video_key}"
            )

        media_asset = MediaAssetService.update_for_content(
            content=content,
            video_path=video_key,
        )

        PipelineStateService.mark_completed(
            content=content,
            step=PipelineStep.RENDER_VIDEO,
            status=ContentStatus.VIDEO_RENDERED,
            message="Video rendered and stored successfully.",
            metadata={
                "video_key": media_asset.video_path,
                "task_id": task_id,
            },
        )

        ContentPipelineNotificationService.notify_video_rendered(content)

        log_task_completed(
            task_name,
            content_id,
            task_id,
            video_key=media_asset.video_path,
        )

        schedule_continue_pipeline(content_id)

        return content_id

    except Exception as exc:
        content = get_content(content_id)

        public_error_message = get_public_error_message(exc)

        PipelineStateService.mark_failed(
            content=content,
            step=PipelineStep.RENDER_VIDEO,
            error_message=public_error_message,
        )

        add_pipeline_event(
            content_id=content_id,
            status="video_render_failed",
            message=public_error_message,
            metadata=get_error_event_metadata(
                exc,
                task_id=task_id,
            ),
        )

        ContentPipelineNotificationService.notify_pipeline_failed(
            content,
            error_message=public_error_message,
        )

        logger.exception(
            "Task failed task=%s task_id=%s content_id=%s public_error_message=%s",
            task_name,
            task_id,
            content_id,
            public_error_message,
        )
        raise

    finally:
        for path in [temp_audio_path, temp_subtitle_path, temp_video_path]:
            if path:
                MediaTempPathService.remove_file_if_exists(path)


@llm_task(bind=True)
def generate_metadata(self, content_id: int):
    task_id = get_task_id(self)
    task_name = "generate_metadata"
    log_task_started(task_name, content_id, task_id)

    try:
        content = get_content(content_id)
        script_payload = get_script_payload(content)
        publication_payload = YouTubePublicationService.get_payload_for_content(content)

        if publication_payload.get("title") and publication_payload.get("description"):
            add_pipeline_event(
                content_id=content_id,
                status="metadata_skipped",
                message="Publishing metadata already exists. Skipping metadata generation.",
                metadata={
                    "title": publication_payload.get("title"),
                    "status": publication_payload.get("status"),
                    "task_id": task_id,
                },
            )

            logger.info(
                "Task skipped task=%s task_id=%s content_id=%s reason=metadata_exists",
                task_name,
                task_id,
                content_id,
            )

            schedule_continue_pipeline(content_id)
            return content_id

        if not script_payload["dialogue"]:
            raise ValueError("Cannot generate metadata because dialogue is empty.")

        add_pipeline_event(
            content_id=content_id,
            status=ContentStatus.METADATA_GENERATING,
            message="Metadata generation started.",
            metadata={
                "task_id": task_id,
            },
        )

        metadata = MetadataService.generate(content)

        publication = YouTubePublicationService.update_metadata_for_content(
            content=content,
            title=metadata["youtube_title"],
            description=metadata["youtube_description"],
            tags=metadata["youtube_tags"],
        )

        PipelineStateService.mark_completed(
            content=content,
            step=PipelineStep.GENERATE_METADATA,
            status=ContentStatus.METADATA_GENERATED,
            message="Metadata generated successfully.",
            metadata={
                "youtube_title": publication.title,
                "youtube_tags": publication.tags,
                "publication_status": publication.status,
                "task_id": task_id,
            },
        )

        log_task_completed(
            task_name,
            content_id,
            task_id,
            publication_status=publication.status,
        )

        schedule_continue_pipeline(content_id)

        return content_id

    except Exception as exc:
        content = get_content(content_id)

        YouTubePublicationService.mark_failed(content, str(exc))

        PipelineStateService.mark_failed(
            content=content,
            step=PipelineStep.GENERATE_METADATA,
            error_message=str(exc),
        )

        logger.exception(
            "Task failed task=%s task_id=%s content_id=%s",
            task_name,
            task_id,
            content_id,
        )
        raise


@default_task(bind=True)
def upload_to_youtube(self, content_id: int):
    task_id = get_task_id(self)
    task_name = "upload_to_youtube"
    log_task_started(task_name, content_id, task_id)

    try:
        content = get_content(content_id)
        media_payload = get_media_payload(content)

        video_path = media_payload.get("video_path")

        if not video_path:
            raise ValueError("Cannot upload to YouTube because video_path is empty.")

        FileOutputGuard.assert_exists_and_not_empty(
            video_path,
            label="Video required for YouTube upload",
        )

        publication = YouTubePublicationService.mark_uploading(content)

        add_pipeline_event(
            content_id=content_id,
            status="youtube_uploading",
            message="YouTube upload started.",
            metadata={
                "video_path": video_path,
                "publication_status": publication.status,
                "task_id": task_id,
            },
        )

        from apps.publishing.services.youtube_service import YouTubeService

        response = YouTubeService().upload_content(content)

        video_id = response.get("id")

        if not video_id:
            raise ValueError("YouTube upload response does not contain video id.")

        publication = YouTubePublicationService.mark_uploaded(
            content=content,
            video_id=video_id,
            response=response,
        )

        content.status = "uploaded"
        content.save(
            update_fields=[
                "status",
                "updated_at",
            ]
        )

        add_pipeline_event(
            content_id=content_id,
            status="uploaded",
            message="Content uploaded to YouTube.",
            metadata={
                "youtube_video_id": publication.video_id,
                "youtube_url": publication.url,
                "publication_status": publication.status,
                "task_id": task_id,
            },
        )

        ContentPipelineNotificationService.notify_youtube_uploaded(
            content,
            youtube_url=publication.url,
        )

        log_task_completed(
            task_name,
            content_id,
            task_id,
            youtube_video_id=publication.video_id,
            publication_status=publication.status,
        )

        return content_id

    except Exception as exc:
        ContentStatusService.set_failed(content_id, str(exc))

        try:
            content = get_content(content_id)
            YouTubePublicationService.mark_failed(content, str(exc))
        except Exception:
            logger.exception(
                "Could not mark YouTube publication as failed task=%s task_id=%s content_id=%s",
                task_name,
                task_id,
                content_id,
            )

        logger.exception(
            "Task failed task=%s task_id=%s content_id=%s",
            task_name,
            task_id,
            content_id,
        )
        raise


@default_task(bind=True)
def finalize_content(self, content_id: int):
    task_id = get_task_id(self)
    task_name = "finalize_content"
    log_task_started(task_name, content_id, task_id)

    try:
        content = get_content(content_id)

        PipelineStateService.mark_completed(
            content=content,
            step=PipelineStep.FINALIZE,
            status=ContentStatus.DONE,
            message="Content pipeline completed successfully.",
            metadata={
                "task_id": task_id,
            },
        )

        log_task_completed(task_name, content_id, task_id)

        return content_id

    except Exception as exc:
        content = get_content(content_id)

        PipelineStateService.mark_failed(
            content=content,
            step=PipelineStep.FINALIZE,
            error_message=str(exc),
        )

        logger.exception(
            "Task failed task=%s task_id=%s content_id=%s",
            task_name,
            task_id,
            content_id,
        )
        raise


# ---------------------------------------------------------------------
# Pipeline Starters
# ---------------------------------------------------------------------

def run_script_pipeline(content_id: int):
    from apps.pipelines.tasks import continue_pipeline

    return continue_pipeline.delay(content_id)


def run_content_pipeline(content_id: int):
    from apps.pipelines.tasks import continue_pipeline

    return continue_pipeline.delay(content_id)


def run_manual_conversation_pipeline(content_id: int):
    from apps.pipelines.tasks import continue_pipeline

    return continue_pipeline.delay(content_id)
