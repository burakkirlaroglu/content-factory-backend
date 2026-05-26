# apps/short/tasks.py

import logging

from apps.content.models import Content
from apps.media.services.file_output_guard import FileOutputGuard
from apps.pipelines.models import ContentPipelineEvent
from apps.short.models import ContentShort
from apps.short.services.short_generator_service import MockShortGeneratorService
from apps.short.services.short_source_service import ShortSourceService
from apps.short.services.short_video_service import ShortVideoService
from config.celery_task_decorators import video_task

logger = logging.getLogger(__name__)


def get_task_id(task) -> str | None:
    return getattr(getattr(task, "request", None), "id", None)


def create_short_event(
    *,
    short: ContentShort,
    status: str,
    message: str,
    metadata: dict | None = None,
):
    base_metadata = {
        "short_id": short.id,
        "mock": True,
        "background_music": True,
        "source_type": short.source_type,
        "source_index": short.source_index,
    }

    if metadata:
        base_metadata.update(metadata)

    ContentPipelineEvent.objects.create(
        content_id=short.content_id,
        status=status,
        message=message,
        metadata=base_metadata,
    )


@video_task(bind=True)
def generate_mock_short(self, short_id: int):
    task_id = get_task_id(self)
    task_name = "generate_mock_short"

    logger.info(
        "Task started task=%s task_id=%s short_id=%s",
        task_name,
        task_id,
        short_id,
    )

    try:
        short = ContentShort.objects.select_related("content").get(id=short_id)

        short.status = ContentShort.Status.RENDERING
        short.error_message = None
        short.save(update_fields=["status", "error_message", "updated_at"])

        create_short_event(
            short=short,
            status="short_rendering",
            message=f"Mock short rendering started. short_id={short.id}",
            metadata={
                "task_id": task_id,
            },
        )

        result = ShortVideoService.render(short)

        audio_path = result["audio_path"]
        video_path = result["video_path"]

        FileOutputGuard.assert_exists_and_not_empty(
            audio_path,
            label="Generated short audio",
        )
        FileOutputGuard.assert_exists_and_not_empty(
            video_path,
            label="Generated short video",
        )

        short.audio_path = audio_path
        short.video_path = video_path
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

        create_short_event(
            short=short,
            status="short_done",
            message=f"Mock short rendered successfully. short_id={short.id}",
            metadata={
                "audio_path": short.audio_path,
                "video_path": short.video_path,
                "task_id": task_id,
            },
        )

        logger.info(
            "Task completed task=%s task_id=%s short_id=%s content_id=%s audio_path=%s video_path=%s",
            task_name,
            task_id,
            short.id,
            short.content_id,
            short.audio_path,
            short.video_path,
        )

        return short.id

    except Exception as exc:
        try:
            short = ContentShort.objects.get(id=short_id)
            short.status = ContentShort.Status.FAILED
            short.error_message = str(exc)
            short.save(update_fields=["status", "error_message", "updated_at"])

            create_short_event(
                short=short,
                status="short_failed",
                message=str(exc),
                metadata={
                    "task_id": task_id,
                },
            )
        except Exception:
            logger.exception(
                "Failed to mark short as failed task=%s task_id=%s short_id=%s",
                task_name,
                task_id,
                short_id,
            )

        logger.exception(
            "Task failed task=%s task_id=%s short_id=%s",
            task_name,
            task_id,
            short_id,
        )
        raise


def create_mock_short_for_content(
    content_id: int,
    short_type: str = ContentShort.ShortType.DAILY_EXPRESSION,
    language_code: str = "en",
    duration_seconds: int = 20,
    source_type: str = "",
    source_index: int | None = None,
):
    logger.info(
        (
            "Creating mock short content_id=%s short_type=%s "
            "language_code=%s duration_seconds=%s source_type=%s source_index=%s"
        ),
        content_id,
        short_type,
        language_code,
        duration_seconds,
        source_type,
        source_index,
    )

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

    create_short_event(
        short=short,
        status="short_created",
        message=f"Mock short created. short_id={short.id}",
        metadata={
            "short_type": short.short_type,
            "duration_seconds": short.duration_seconds,
            "source_payload": short.source_payload,
        },
    )

    task = generate_mock_short.delay(short.id)

    logger.info(
        "Mock short render task dispatched short_id=%s content_id=%s task_id=%s",
        short.id,
        content.id,
        task.id,
    )

    return short, task