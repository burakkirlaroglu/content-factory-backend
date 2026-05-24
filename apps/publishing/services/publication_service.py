# apps/publishing/services/publication_service.py

from apps.publishing.models import ContentYouTubePublication


class YouTubePublicationService:
    """
    Canonical YouTube publication access layer.

    Source of truth:
    - ContentYouTubePublication.title
    - ContentYouTubePublication.description
    - ContentYouTubePublication.tags
    - ContentYouTubePublication.video_id
    - ContentYouTubePublication.url
    - ContentYouTubePublication.status
    - ContentYouTubePublication.raw_response

    This service must not read/write legacy Content YouTube fields.
    """

    @classmethod
    def get_payload_for_content(cls, content) -> dict:
        publication = cls._get_publication(content)

        if publication is None:
            return {
                "title": "",
                "description": "",
                "tags": [],
                "video_id": "",
                "url": "",
                "status": "draft",
                "raw_response": None,
            }

        return {
            "title": publication.title or "",
            "description": publication.description or "",
            "tags": cls._safe_list(publication.tags),
            "video_id": publication.video_id or "",
            "url": publication.url or "",
            "status": publication.status or "draft",
            "raw_response": getattr(publication, "raw_response", None),
        }

    @classmethod
    def get_or_create_for_content(cls, content):
        publication, _ = ContentYouTubePublication.objects.get_or_create(
            content=content,
        )
        return publication

    @classmethod
    def update_metadata_for_content(
        cls,
        *,
        content,
        title,
        description,
        tags,
    ):
        publication = cls.get_or_create_for_content(content)

        publication.title = title or ""
        publication.description = description or ""
        publication.tags = cls._safe_list(tags)
        publication.status = publication.status or "draft"
        publication.save(
            update_fields=[
                "title",
                "description",
                "tags",
                "status",
                "updated_at",
            ]
        )

        return publication

    @classmethod
    def mark_uploading(cls, content):
        publication = cls.get_or_create_for_content(content)

        publication.status = "uploading"
        publication.save(
            update_fields=[
                "status",
                "updated_at",
            ]
        )

        return publication

    @classmethod
    def mark_uploaded(cls, *, content, video_id, response=None):
        publication = cls.get_or_create_for_content(content)

        publication.video_id = video_id or ""
        publication.url = cls._build_youtube_url(video_id)
        publication.status = "uploaded"

        update_fields = [
            "video_id",
            "url",
            "status",
            "updated_at",
        ]

        if hasattr(publication, "raw_response"):
            publication.raw_response = response or {}
            update_fields.append("raw_response")

        publication.save(update_fields=update_fields)

        return publication

    @classmethod
    def mark_failed(cls, content, error_message: str):
        publication = cls.get_or_create_for_content(content)

        publication.status = "failed"

        update_fields = [
            "status",
            "updated_at",
        ]

        if hasattr(publication, "error_message"):
            publication.error_message = error_message or ""
            update_fields.append("error_message")

        publication.save(update_fields=update_fields)

        return publication

    @classmethod
    def clear_for_content(cls, content):
        publication = cls.get_or_create_for_content(content)

        publication.title = ""
        publication.description = ""
        publication.tags = []
        publication.video_id = ""
        publication.url = ""
        publication.status = "draft"

        update_fields = [
            "title",
            "description",
            "tags",
            "video_id",
            "url",
            "status",
            "updated_at",
        ]

        if hasattr(publication, "raw_response"):
            publication.raw_response = {}
            update_fields.append("raw_response")

        if hasattr(publication, "error_message"):
            publication.error_message = ""
            update_fields.append("error_message")

        publication.save(update_fields=update_fields)

        return publication

    @staticmethod
    def _get_publication(content):
        try:
            return content.youtube_publication
        except ContentYouTubePublication.DoesNotExist:
            return None

    @staticmethod
    def _safe_list(value):
        if value is None:
            return []

        if isinstance(value, list):
            return value

        return []

    @staticmethod
    def _build_youtube_url(video_id: str | None) -> str:
        if not video_id:
            return ""

        return f"https://www.youtube.com/watch?v={video_id}"