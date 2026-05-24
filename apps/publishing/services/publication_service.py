from __future__ import annotations

from typing import Any

from django.utils import timezone

from apps.content.models import Content
from apps.publishing.models import ContentYouTubePublication


class YouTubePublicationService:
    """
    Content'e ait YouTube publish bilgisinin tek okuma/yazma noktası.

    Yeni source of truth:
    - ContentYouTubePublication.title
    - ContentYouTubePublication.description
    - ContentYouTubePublication.tags
    - ContentYouTubePublication.video_id
    - ContentYouTubePublication.status

    Geçiş döneminde legacy Content alanları da sync edilir:
    - content.youtube_title
    - content.youtube_description
    - content.youtube_tags
    - content.youtube_video_id
    """

    @classmethod
    def get_or_create_for_content(
        cls,
        content: Content,
    ) -> ContentYouTubePublication:
        publication, _ = ContentYouTubePublication.objects.get_or_create(
            content=content,
            defaults={
                "title": getattr(content, "youtube_title", None),
                "description": getattr(content, "youtube_description", None),
                "tags": cls._safe_list(getattr(content, "youtube_tags", None)),
                "video_id": getattr(content, "youtube_video_id", None),
                "status": cls._initial_status_from_content(content),
            },
        )

        return publication

    @classmethod
    def get_payload_for_content(cls, content: Content) -> dict[str, Any]:
        publication = cls.get_or_create_for_content(content)

        return {
            "title": publication.title,
            "description": publication.description,
            "tags": cls._safe_list(publication.tags),
            "video_id": publication.video_id,
            "url": publication.url,
            "status": publication.status,
            "error_message": publication.error_message,
            "uploaded_at": publication.uploaded_at,
            "extra": publication.extra or {},
        }

    @classmethod
    def update_metadata_for_content(
        cls,
        content: Content,
        title: str | None = None,
        description: str | None = None,
        tags: list[str] | None = None,
        sync_legacy_content_fields: bool = True,
    ) -> ContentYouTubePublication:
        publication = cls.get_or_create_for_content(content)

        update_fields = ["updated_at"]

        if title is not None:
            publication.title = title
            update_fields.append("title")

        if description is not None:
            publication.description = description
            update_fields.append("description")

        if tags is not None:
            publication.tags = cls._safe_list(tags)
            update_fields.append("tags")

        publication.status = ContentYouTubePublication.Status.METADATA_GENERATED
        update_fields.append("status")

        publication.error_message = None
        update_fields.append("error_message")

        publication.save(update_fields=update_fields)

        if sync_legacy_content_fields:
            cls._sync_legacy_metadata_fields(
                content=content,
                title=title,
                description=description,
                tags=tags,
            )

        return publication

    @classmethod
    def mark_uploading(
        cls,
        content: Content,
    ) -> ContentYouTubePublication:
        publication = cls.get_or_create_for_content(content)

        publication.status = ContentYouTubePublication.Status.UPLOADING
        publication.error_message = None
        publication.save(
            update_fields=[
                "status",
                "error_message",
                "updated_at",
            ]
        )

        return publication

    @classmethod
    def mark_uploaded(
        cls,
        content: Content,
        video_id: str,
        response: dict[str, Any] | None = None,
        sync_legacy_content_fields: bool = True,
    ) -> ContentYouTubePublication:
        publication = cls.get_or_create_for_content(content)

        publication.video_id = video_id
        publication.url = cls._build_youtube_url(video_id)
        publication.status = ContentYouTubePublication.Status.UPLOADED
        publication.error_message = None
        publication.uploaded_at = timezone.now()

        if response is not None:
            publication.extra = {
                **(publication.extra or {}),
                "last_upload_response": response,
            }

        publication.save(
            update_fields=[
                "video_id",
                "url",
                "status",
                "error_message",
                "uploaded_at",
                "extra",
                "updated_at",
            ]
        )

        if sync_legacy_content_fields:
            cls._sync_legacy_upload_fields(
                content=content,
                video_id=video_id,
            )

        return publication

    @classmethod
    def mark_failed(
        cls,
        content: Content,
        error_message: str,
    ) -> ContentYouTubePublication:
        publication = cls.get_or_create_for_content(content)

        publication.status = ContentYouTubePublication.Status.FAILED
        publication.error_message = error_message
        publication.save(
            update_fields=[
                "status",
                "error_message",
                "updated_at",
            ]
        )

        return publication

    @staticmethod
    def _initial_status_from_content(content: Content) -> str:
        if getattr(content, "youtube_video_id", None):
            return ContentYouTubePublication.Status.UPLOADED

        if getattr(content, "youtube_title", None) or getattr(content, "youtube_description", None):
            return ContentYouTubePublication.Status.METADATA_GENERATED

        return ContentYouTubePublication.Status.DRAFT

    @staticmethod
    def _build_youtube_url(video_id: str) -> str:
        return f"https://www.youtube.com/watch?v={video_id}"

    @classmethod
    def _sync_legacy_metadata_fields(
        cls,
        content: Content,
        title: str | None = None,
        description: str | None = None,
        tags: list[str] | None = None,
    ) -> None:
        update_fields = ["updated_at"]

        if title is not None and hasattr(content, "youtube_title"):
            content.youtube_title = title
            update_fields.append("youtube_title")

        if description is not None and hasattr(content, "youtube_description"):
            content.youtube_description = description
            update_fields.append("youtube_description")

        if tags is not None and hasattr(content, "youtube_tags"):
            content.youtube_tags = cls._safe_list(tags)
            update_fields.append("youtube_tags")

        if len(update_fields) > 1:
            content.save(update_fields=update_fields)

    @staticmethod
    def _sync_legacy_upload_fields(
        content: Content,
        video_id: str,
    ) -> None:
        update_fields = ["updated_at"]

        if hasattr(content, "youtube_video_id"):
            content.youtube_video_id = video_id
            update_fields.append("youtube_video_id")

        if len(update_fields) > 1:
            content.save(update_fields=update_fields)

    @staticmethod
    def _safe_list(value: Any) -> list[Any]:
        if isinstance(value, list):
            return value

        if isinstance(value, str):
            return [
                item.strip()
                for item in value.split(",")
                if item.strip()
            ]

        return []