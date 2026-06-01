# apps/media/services/media_asset_service.py

from __future__ import annotations

from apps.media.models import ContentMediaAsset


class MediaAssetService:
    """
    Canonical media asset access layer.

    Source of truth:
    - ContentMediaAsset.audio_path
    - ContentMediaAsset.subtitle_path
    - ContentMediaAsset.video_path
    - ContentMediaAsset.thumbnail_path
    - ContentMediaAsset.duration_seconds

    This service intentionally does not read/write legacy Content media fields.

    Compatibility note:
    Some views may still call get_or_create_for_content().
    That method returns the canonical ContentMediaAsset instance and creates
    an empty one if it does not exist.
    """

    @classmethod
    def get_or_create_for_content(cls, content) -> ContentMediaAsset:
        """
        Return the canonical ContentMediaAsset instance for a content item.

        This does not sync from legacy Content fields.
        If no media asset exists yet, an empty canonical row is created.
        """

        media_asset, _ = ContentMediaAsset.objects.get_or_create(
            content=content,
            defaults=cls._build_default_payload(),
        )

        return media_asset

    @classmethod
    def get_payload_for_content(cls, content) -> dict:
        """
        Return a safe dict payload for frontend/API responses.
        """

        media_asset = cls._get_media_asset(content)

        if media_asset is None:
            return cls._build_default_payload()

        return cls._serialize_media_asset(media_asset)

    @classmethod
    def update_for_content(
        cls,
        *,
        content,
        audio_path=None,
        subtitle_path=None,
        video_path=None,
        thumbnail_path=None,
        duration_seconds=None,
    ) -> ContentMediaAsset:
        """
        Create/update canonical media asset fields for a content item.

        Only fields explicitly passed as non-None are updated.
        Empty strings are allowed and stored as "".
        """

        media_asset = cls.get_or_create_for_content(content)

        update_fields = []

        if audio_path is not None:
            media_asset.audio_path = audio_path or ""
            update_fields.append("audio_path")

        if subtitle_path is not None:
            media_asset.subtitle_path = subtitle_path or ""
            update_fields.append("subtitle_path")

        if video_path is not None:
            media_asset.video_path = video_path or ""
            update_fields.append("video_path")

        if thumbnail_path is not None and hasattr(media_asset, "thumbnail_path"):
            media_asset.thumbnail_path = thumbnail_path or ""
            update_fields.append("thumbnail_path")

        if duration_seconds is not None and hasattr(media_asset, "duration_seconds"):
            media_asset.duration_seconds = duration_seconds
            update_fields.append("duration_seconds")

        cls._save_if_needed(media_asset, update_fields)

        return media_asset

    @classmethod
    def clear_for_content(cls, content) -> ContentMediaAsset:
        """
        Clear canonical media asset fields for a content item.
        """

        media_asset = cls.get_or_create_for_content(content)

        update_fields = []

        media_asset.audio_path = ""
        update_fields.append("audio_path")

        media_asset.subtitle_path = ""
        update_fields.append("subtitle_path")

        media_asset.video_path = ""
        update_fields.append("video_path")

        if hasattr(media_asset, "thumbnail_path"):
            media_asset.thumbnail_path = ""
            update_fields.append("thumbnail_path")

        if hasattr(media_asset, "duration_seconds"):
            media_asset.duration_seconds = None
            update_fields.append("duration_seconds")

        cls._save_if_needed(media_asset, update_fields)

        return media_asset

    @classmethod
    def _get_media_asset(cls, content):
        try:
            return content.media_asset
        except ContentMediaAsset.DoesNotExist:
            return None

    @staticmethod
    def _build_default_payload() -> dict:
        return {
            "audio_path": "",
            "subtitle_path": "",
            "video_path": "",
            "thumbnail_path": "",
            "duration_seconds": None,
        }

    @staticmethod
    def _serialize_media_asset(media_asset: ContentMediaAsset) -> dict:
        return {
            "audio_path": media_asset.audio_path or "",
            "subtitle_path": media_asset.subtitle_path or "",
            "video_path": media_asset.video_path or "",
            "thumbnail_path": getattr(media_asset, "thumbnail_path", "") or "",
            "duration_seconds": getattr(media_asset, "duration_seconds", None),
        }

    @staticmethod
    def _save_if_needed(media_asset: ContentMediaAsset, update_fields: list[str]) -> None:
        if not update_fields:
            return

        if hasattr(media_asset, "updated_at"):
            update_fields.append("updated_at")

        media_asset.save(update_fields=update_fields)