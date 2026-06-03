# apps/publishing/services/export_metadata_service.py

from apps.publishing.models import ContentExportMetadata


class ExportMetadataService:
    """
    Platform-neutral export metadata access layer.

    Core product responsibility:
    - title
    - description
    - tags
    - status
    - error_message
    - extra

    This service does not upload to any external platform.
    It does not store platform tokens, platform URLs, or platform IDs.
    """

    @classmethod
    def get_payload_for_content(cls, content) -> dict:
        metadata = cls._get_metadata(content)

        if metadata is None:
            return {
                "title": "",
                "description": "",
                "tags": [],
                "status": "draft",
                "extra": {},
            }

        return {
            "title": metadata.title or "",
            "description": metadata.description or "",
            "tags": cls._safe_list(metadata.tags),
            "status": metadata.status or "draft",
            "extra": metadata.extra or {},
        }

    @classmethod
    def get_or_create_for_content(cls, content):
        metadata, _ = ContentExportMetadata.objects.get_or_create(
            content=content,
        )
        return metadata

    @classmethod
    def update_for_content(
        cls,
        *,
        content,
        title,
        description,
        tags,
        extra=None,
    ):
        metadata = cls.get_or_create_for_content(content)

        metadata.title = title or ""
        metadata.description = description or ""
        metadata.tags = cls._safe_list(tags)
        metadata.status = ContentExportMetadata.Status.GENERATED
        metadata.error_message = ""
        metadata.extra = extra or metadata.extra or {}

        metadata.save(
            update_fields=[
                "title",
                "description",
                "tags",
                "status",
                "error_message",
                "extra",
                "updated_at",
            ]
        )

        return metadata

    @classmethod
    def mark_failed(cls, content, error_message: str):
        metadata = cls.get_or_create_for_content(content)

        metadata.status = ContentExportMetadata.Status.FAILED
        metadata.error_message = error_message or ""

        metadata.save(
            update_fields=[
                "status",
                "error_message",
                "updated_at",
            ]
        )

        return metadata

    @classmethod
    def clear_for_content(cls, content):
        metadata = cls.get_or_create_for_content(content)

        metadata.title = ""
        metadata.description = ""
        metadata.tags = []
        metadata.status = ContentExportMetadata.Status.DRAFT
        metadata.error_message = ""
        metadata.extra = {}

        metadata.save(
            update_fields=[
                "title",
                "description",
                "tags",
                "status",
                "error_message",
                "extra",
                "updated_at",
            ]
        )

        return metadata

    @staticmethod
    def _get_metadata(content):
        try:
            return content.export_metadata
        except ContentExportMetadata.DoesNotExist:
            return None

    @staticmethod
    def _safe_list(value):
        if value is None:
            return []

        if isinstance(value, list):
            return value

        if isinstance(value, str):
            return [
                item.strip()
                for item in value.split(",")
                if item.strip()
            ]

        return []