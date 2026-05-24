from __future__ import annotations

from typing import Any

from apps.content.models import Content
from apps.scripts.models import ContentScript


class ScriptDataService:
    """
    Content'e ait script datasının tek okuma/yazma noktası.

    Yeni source of truth:
    - ContentScript.scene
    - ContentScript.dialogue
    - ContentScript.timeline
    - ContentScript.manual_conversation_payload

    Geçiş döneminde legacy Content alanları da sync edilir:
    - content.scene
    - content.dialogue
    - content.timeline
    - content.manual_conversation_payload
    """

    @classmethod
    def get_or_create_for_content(cls, content: Content) -> ContentScript:
        script, _ = ContentScript.objects.get_or_create(
            content=content,
            defaults={
                "scene": getattr(content, "scene", None),
                "dialogue": cls._safe_list(getattr(content, "dialogue", None)),
                "timeline": cls._safe_list(getattr(content, "timeline", None)),
                "manual_conversation_payload": cls._safe_dict(
                    getattr(content, "manual_conversation_payload", None)
                ),
                "source_type": cls._initial_source_type(content),
            },
        )

        return script

    @classmethod
    def get_payload_for_content(cls, content: Content) -> dict[str, Any]:
        script = cls.get_or_create_for_content(content)

        return {
            "scene": script.scene,
            "dialogue": cls._safe_list(script.dialogue),
            "timeline": cls._safe_list(script.timeline),
            "manual_conversation_payload": cls._safe_dict(
                script.manual_conversation_payload
            ),
            "source_type": script.source_type,
            "extra": script.extra or {},
        }

    @classmethod
    def update_for_content(
        cls,
        content: Content,
        scene: str | None = None,
        dialogue: list[dict[str, Any]] | None = None,
        timeline: list[dict[str, Any]] | None = None,
        manual_conversation_payload: dict[str, Any] | None = None,
        source_type: str | None = None,
        extra: dict[str, Any] | None = None,
        sync_legacy_content_fields: bool = True,
    ) -> ContentScript:
        script = cls.get_or_create_for_content(content)

        update_fields = ["updated_at"]

        if scene is not None:
            script.scene = scene
            update_fields.append("scene")

        if dialogue is not None:
            script.dialogue = cls._safe_list(dialogue)
            update_fields.append("dialogue")

        if timeline is not None:
            script.timeline = cls._safe_list(timeline)
            update_fields.append("timeline")

        if manual_conversation_payload is not None:
            script.manual_conversation_payload = cls._safe_dict(
                manual_conversation_payload
            )
            update_fields.append("manual_conversation_payload")

        if source_type is not None:
            script.source_type = source_type
            update_fields.append("source_type")

        if extra is not None:
            script.extra = cls._safe_dict(extra)
            update_fields.append("extra")

        script.save(update_fields=update_fields)

        if sync_legacy_content_fields:
            cls._sync_legacy_content_fields(
                content=content,
                scene=scene,
                dialogue=dialogue,
                timeline=timeline,
                manual_conversation_payload=manual_conversation_payload,
            )

        return script

    @classmethod
    def clear_for_content(
        cls,
        content: Content,
        sync_legacy_content_fields: bool = True,
    ) -> ContentScript:
        script = cls.get_or_create_for_content(content)

        script.scene = None
        script.dialogue = []
        script.timeline = []
        script.manual_conversation_payload = {}
        script.extra = {}
        script.save(
            update_fields=[
                "scene",
                "dialogue",
                "timeline",
                "manual_conversation_payload",
                "extra",
                "updated_at",
            ]
        )

        if sync_legacy_content_fields:
            content.scene = None
            content.dialogue = None
            content.timeline = None
            content.manual_conversation_payload = None
            content.save(
                update_fields=[
                    "scene",
                    "dialogue",
                    "timeline",
                    "manual_conversation_payload",
                    "updated_at",
                ]
            )

        return script

    @classmethod
    def _sync_legacy_content_fields(
        cls,
        content: Content,
        scene: str | None = None,
        dialogue: list[dict[str, Any]] | None = None,
        timeline: list[dict[str, Any]] | None = None,
        manual_conversation_payload: dict[str, Any] | None = None,
    ) -> None:
        update_fields = ["updated_at"]

        if scene is not None and hasattr(content, "scene"):
            content.scene = scene
            update_fields.append("scene")

        if dialogue is not None and hasattr(content, "dialogue"):
            content.dialogue = cls._safe_list(dialogue)
            update_fields.append("dialogue")

        if timeline is not None and hasattr(content, "timeline"):
            content.timeline = cls._safe_list(timeline)
            update_fields.append("timeline")

        if (
            manual_conversation_payload is not None
            and hasattr(content, "manual_conversation_payload")
        ):
            content.manual_conversation_payload = cls._safe_dict(
                manual_conversation_payload
            )
            update_fields.append("manual_conversation_payload")

        if len(update_fields) > 1:
            content.save(update_fields=update_fields)

    @staticmethod
    def _initial_source_type(content: Content) -> str:
        if getattr(content, "pipeline_type", None) == "manual_conversation":
            return ContentScript.SourceType.MANUAL

        return ContentScript.SourceType.AI

    @staticmethod
    def _safe_list(value: Any) -> list[Any]:
        if isinstance(value, list):
            return value

        return []

    @staticmethod
    def _safe_dict(value: Any) -> dict[str, Any]:
        if isinstance(value, dict):
            return value

        return {}