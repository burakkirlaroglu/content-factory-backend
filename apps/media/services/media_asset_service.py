from __future__ import annotations

from typing import Any

from apps.content.models import Content
from apps.media.models import ContentMediaAsset


class MediaAssetService:
    """
    Content'e ait media output bilgisinin tek okuma/yazma noktası.

    Yeni source of truth:
    - ContentMediaAsset.audio_path
    - ContentMediaAsset.subtitle_path
    - ContentMediaAsset.video_path

    Geçiş döneminde legacy Content alanları da sync edilir:
    - content.audio_path
    - content.subtitle_path
    - content.video_path
    """

    @classmethod
    def get_or_create_for_content(cls, content: Content) -> ContentMediaAsset:
        media_asset, _ = ContentMediaAsset.objects.get_or_create(
            content=content,
            defaults={
                "audio_path": getattr(content, "audio_path", None),
                "subtitle_path": getattr(content, "subtitle_path", None),
                "video_path": getattr(content, "video_path", None),
            },
        )

        return media_asset

    @classmethod
    def get_payload_for_content(cls, content: Content) -> dict[str, Any]:
        media_asset = cls.get_or_create_for_content(content)

        return {
            "audio_path": media_asset.audio_path,
            "subtitle_path": media_asset.subtitle_path,
            "video_path": media_asset.video_path,
            "thumbnail_path": media_asset.thumbnail_path,
            "duration_seconds": media_asset.duration_seconds,
            "extra": media_asset.extra or {},
        }

    @classmethod
    def update_for_content(
        cls,
        content: Content,
        audio_path: str | None = None,
        subtitle_path: str | None = None,
        video_path: str | None = None,
        thumbnail_path: str | None = None,
        duration_seconds: float | None = None,
        extra: dict[str, Any] | None = None,
        sync_legacy_content_fields: bool = True,
    ) -> ContentMediaAsset:
        media_asset = cls.get_or_create_for_content(content)

        update_fields = ["updated_at"]

        if audio_path is not None:
            media_asset.audio_path = audio_path
            update_fields.append("audio_path")

        if subtitle_path is not None:
            media_asset.subtitle_path = subtitle_path
            update_fields.append("subtitle_path")

        if video_path is not None:
            media_asset.video_path = video_path
            update_fields.append("video_path")

        if thumbnail_path is not None:
            media_asset.thumbnail_path = thumbnail_path
            update_fields.append("thumbnail_path")

        if duration_seconds is not None:
            media_asset.duration_seconds = duration_seconds
            update_fields.append("duration_seconds")

        if extra is not None:
            media_asset.extra = extra
            update_fields.append("extra")

        media_asset.save(update_fields=update_fields)

        if sync_legacy_content_fields:
            cls._sync_legacy_content_fields(
                content=content,
                audio_path=audio_path,
                subtitle_path=subtitle_path,
                video_path=video_path,
            )

        return media_asset

    @classmethod
    def clear_for_content(
        cls,
        content: Content,
        sync_legacy_content_fields: bool = True,
    ) -> ContentMediaAsset:
        media_asset = cls.get_or_create_for_content(content)

        media_asset.audio_path = None
        media_asset.subtitle_path = None
        media_asset.video_path = None
        media_asset.thumbnail_path = None
        media_asset.duration_seconds = None
        media_asset.extra = {}
        media_asset.save(
            update_fields=[
                "audio_path",
                "subtitle_path",
                "video_path",
                "thumbnail_path",
                "duration_seconds",
                "extra",
                "updated_at",
            ]
        )

        if sync_legacy_content_fields:
            content.audio_path = None
            content.subtitle_path = None
            content.video_path = None
            content.save(
                update_fields=[
                    "audio_path",
                    "subtitle_path",
                    "video_path",
                    "updated_at",
                ]
            )

        return media_asset

    @staticmethod
    def _sync_legacy_content_fields(
        content: Content,
        audio_path: str | None = None,
        subtitle_path: str | None = None,
        video_path: str | None = None,
    ) -> None:
        update_fields = ["updated_at"]

        if audio_path is not None and hasattr(content, "audio_path"):
            content.audio_path = audio_path
            update_fields.append("audio_path")

        if subtitle_path is not None and hasattr(content, "subtitle_path"):
            content.subtitle_path = subtitle_path
            update_fields.append("subtitle_path")

        if video_path is not None and hasattr(content, "video_path"):
            content.video_path = video_path
            update_fields.append("video_path")

        if len(update_fields) > 1:
            content.save(update_fields=update_fields)