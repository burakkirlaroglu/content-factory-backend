# apps/short/tasks.py

import logging

from apps.content.models import Content
from apps.pipelines.models import ContentPipelineEvent
from apps.short.models import ContentShort
from apps.short.services.short_generator_service import MockShortGeneratorService
from apps.short.services.short_source_service import ShortSourceService
from apps.short.services.short_video_service import ShortVideoService
from config.celery_task_decorators import video_task

logger = logging.getLogger(__name__)


@video_task(bind=True)
def generate_mock_short(self, short_id: int):
    try:
        short = ContentShort.objects.select_related("content").get(id=short_id)

        short.status = ContentShort.Status.RENDERING
        short.error_message = None
        short.save(update_fields=["status", "error_message", "updated_at"])

        ContentPipelineEvent.objects.create(
            content_id=short.content_id,
            status="short_rendering",
            message=f"Mock short rendering started. short_id={short.id}",
            metadata={
                "short_id": short.id,
                "mock": True,
                "background_music": True,
                "source_type": short.source_type,
                "source_index": short.source_index,
            },
        )

        result = ShortVideoService.render(short)

        short.audio_path = result["audio_path"]
        short.video_path = result["video_path"]
        short.status = ContentShort.Status.DONE
        short.error_message = None
        short.save(
            update_fields=[
                "audio_path",
                "video_path",
                "status",
                "error_message",
                "updated_at",
            ]
        )

        ContentPipelineEvent.objects.create(
            content_id=short.content_id,
            status="short_done",
            message=f"Mock short rendered successfully. short_id={short.id}",
            metadata={
                "short_id": short.id,
                "audio_path": short.audio_path,
                "video_path": short.video_path,
                "mock": True,
                "background_music": True,
                "source_type": short.source_type,
                "source_index": short.source_index,
            },
        )

        logger.info("Mock short rendered short_id=%s", short.id)
        return short.id

    except Exception as exc:
        try:
            short = ContentShort.objects.get(id=short_id)
            short.status = ContentShort.Status.FAILED
            short.error_message = str(exc)
            short.save(update_fields=["status", "error_message", "updated_at"])

            ContentPipelineEvent.objects.create(
                content_id=short.content_id,
                status="short_failed",
                message=str(exc),
                metadata={
                    "short_id": short.id,
                    "mock": True,
                    "background_music": True,
                    "source_type": getattr(short, "source_type", ""),
                    "source_index": getattr(short, "source_index", None),
                },
            )
        except Exception:
            logger.exception("Failed to mark short as failed short_id=%s", short_id)

        logger.exception("Mock short rendering failed short_id=%s", short_id)
        raise


def create_mock_short_for_content(
    content_id: int,
    short_type: str = ContentShort.ShortType.DAILY_EXPRESSION,
    language_code: str = "en",
    duration_seconds: int = 20,
    source_type: str = "",
    source_index: int | None = None,
):
    content = Content.objects.get(id=content_id)

    source_payload = {}

    if source_type:
        source_payload = ShortSourceService.get_source_payload(
            content=content,
            source_type=source_type,
            source_index=source_index,
        )

    data = MockShortGeneratorService.generate(
        content=content,
        short_type=short_type,
        language_code=language_code,
        duration_seconds=duration_seconds,
        source_payload=source_payload or None,
    )

    short = ContentShort.objects.create(
        content=content,
        short_type=short_type,
        language_code=language_code,
        title=data["title"],
        script=data["script"],
        segments=data["segments"],
        duration_seconds=duration_seconds,
        source_type=source_type or "",
        source_index=source_index,
        source_payload=source_payload,
        status=ContentShort.Status.DRAFT,
    )

    ContentPipelineEvent.objects.create(
        content_id=content.id,
        status="short_created",
        message=f"Mock short created. short_id={short.id}",
        metadata={
            "short_id": short.id,
            "short_type": short.short_type,
            "duration_seconds": short.duration_seconds,
            "mock": True,
            "background_music": True,
            "source_type": short.source_type,
            "source_index": short.source_index,
            "source_payload": short.source_payload,
        },
    )

    task = generate_mock_short.delay(short.id)

    return short, task