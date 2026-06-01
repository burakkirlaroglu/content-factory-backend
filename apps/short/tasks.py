import logging

from apps.content.models import Content
from apps.media.services.file_output_guard import FileOutputGuard
from apps.media.services.media_temp_path_service import MediaTempPathService
from apps.media.storage.key_builder import GeneratedMediaStorageKeyBuilder
from apps.media.storage.service import GeneratedMediaStorageService
from apps.pipelines.models import ContentPipelineEvent
from apps.short.models import ContentShort
from apps.short.services.short_generator_service import ShortGeneratorService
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
def generate_short(self, short_id: int):
    task_id = get_task_id(self)
    task_name = "generate_short"

    logger.info(
        "Task started task=%s task_id=%s short_id=%s",
        task_name,
        task_id,
        short_id,
    )

    temp_audio_path = None
    temp_video_path = None

    try:
        short = ContentShort.objects.select_related("content").get(id=short_id)

        existing_audio_key = short.audio_path
        existing_video_key = short.video_path

        if (
            existing_audio_key
            and existing_video_key
            and GeneratedMediaStorageService.exists(key=existing_audio_key)
            and GeneratedMediaStorageService.exists(key=existing_video_key)
        ):
            create_short_event(
                short=short,
                status="short_skipped",
                message=f"Short media already exists in storage. short_id={short.id}",
                metadata={
                    "audio_key": existing_audio_key,
                    "video_key": existing_video_key,
                    "task_id": task_id,
                },
            )

            logger.info(
                (
                    "Task skipped task=%s task_id=%s short_id=%s "
                    "reason=short_media_exists audio_key=%s video_key=%s"
                ),
                task_name,
                task_id,
                short.id,
                existing_audio_key,
                existing_video_key,
            )

            return short.id

        short.status = ContentShort.Status.RENDERING
        short.error_message = None
        short.save(update_fields=["status", "error_message", "updated_at"])

        create_short_event(
            short=short,
            status="short_rendering",
            message=f"Short rendering started. short_id={short.id}",
            metadata={
                "task_id": task_id,
            },
        )

        result = ShortVideoService.render(short)

        temp_audio_path = result["audio_path"]
        temp_video_path = result["video_path"]

        FileOutputGuard.assert_exists_and_not_empty(
            temp_audio_path,
            label="Generated temporary short audio",
        )
        FileOutputGuard.assert_exists_and_not_empty(
            temp_video_path,
            label="Generated temporary short video",
        )

        audio_key = GeneratedMediaStorageKeyBuilder.short_audio(short.id)
        video_key = GeneratedMediaStorageKeyBuilder.short_video(short.id)

        GeneratedMediaStorageService.upload_file(
            local_path=temp_audio_path,
            key=audio_key,
            content_type="audio/mpeg",
        )
        GeneratedMediaStorageService.upload_file(
            local_path=temp_video_path,
            key=video_key,
            content_type="video/mp4",
        )

        if not GeneratedMediaStorageService.exists(key=audio_key):
            raise ValueError(
                f"Uploaded short audio object does not exist in storage. key={audio_key}"
            )

        if not GeneratedMediaStorageService.exists(key=video_key):
            raise ValueError(
                f"Uploaded short video object does not exist in storage. key={video_key}"
            )

        short.audio_path = audio_key
        short.video_path = video_key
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
            message=f"Short rendered and stored successfully. short_id={short.id}",
            metadata={
                "audio_key": short.audio_path,
                "video_key": short.video_path,
                "task_id": task_id,
            },
        )

        logger.info(
            (
                "Task completed task=%s task_id=%s short_id=%s content_id=%s "
                "audio_key=%s video_key=%s"
            ),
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

    finally:
        for path in [temp_audio_path, temp_video_path]:
            if path:
                MediaTempPathService.remove_file_if_exists(path)


def create_shorts_for_content(
    content_id: int,
    short_type: str = ContentShort.ShortType.DAILY_EXPRESSION,
    language_code: str = "en",
    duration_seconds: int = 20,
    source_type: str = "",
    source_index: int | None = None,
):
    logger.info(
        (
            "Creating short content_id=%s short_type=%s "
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

    data = ShortGeneratorService.generate(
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
        source_type=source_type or data["script"].get("source_type", ""),
        source_index=source_index if source_index is not None else data["script"].get("source_index"),
        source_payload=source_payload or data["script"].get("source", {}),
        status=ContentShort.Status.DRAFT,
    )

    create_short_event(
        short=short,
        status="short_created",
        message=f"Short created from real content source. short_id={short.id}",
        metadata={
            "short_type": short.short_type,
            "duration_seconds": short.duration_seconds,
            "source_payload": short.source_payload,
        },
    )

    task = generate_short.delay(short.id)

    logger.info(
        "Short render task dispatched short_id=%s content_id=%s task_id=%s",
        short.id,
        content.id,
        task.id,
    )

    return short, task