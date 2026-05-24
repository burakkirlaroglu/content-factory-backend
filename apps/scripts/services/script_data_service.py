# apps/scripts/services/script_data_service.py

from apps.scripts.models import ContentScript


class ScriptDataService:
    """
    Canonical script data access layer.

    Source of truth:
    - ContentScript.scene
    - ContentScript.dialogue
    - ContentScript.timeline
    - ContentScript.manual_conversation_payload

    This service must not read/write legacy Content script fields.
    """

    @classmethod
    def get_payload_for_content(cls, content) -> dict:
        script = cls._get_script(content)

        if script is None:
            return {
                "scene": "",
                "dialogue": [],
                "timeline": [],
                "manual_conversation_payload": None,
            }

        return {
            "scene": script.scene or "",
            "dialogue": cls._safe_list(script.dialogue),
            "timeline": cls._safe_list(script.timeline),
            "manual_conversation_payload": script.manual_conversation_payload,
        }

    @classmethod
    def update_for_content(
            cls,
            *,
            content,
            scene=None,
            dialogue=None,
            timeline=None,
            manual_conversation_payload=None,
            source_type=None,
    ):
        script, _ = ContentScript.objects.get_or_create(content=content)

        update_fields = []

        if scene is not None:
            script.scene = scene or ""
            update_fields.append("scene")

        if dialogue is not None:
            script.dialogue = cls._safe_list(dialogue)
            update_fields.append("dialogue")

        if timeline is not None:
            script.timeline = cls._safe_list(timeline)
            update_fields.append("timeline")

        if manual_conversation_payload is not None:
            script.manual_conversation_payload = manual_conversation_payload or {}
            update_fields.append("manual_conversation_payload")

        if source_type is not None and hasattr(script, "source_type"):
            script.source_type = source_type or ""
            update_fields.append("source_type")

        if update_fields:
            update_fields.append("updated_at")
            script.save(update_fields=update_fields)

        return script

    @classmethod
    def clear_for_content(cls, content):
        script, _ = ContentScript.objects.get_or_create(content=content)

        script.scene = ""
        script.dialogue = []
        script.timeline = []
        script.manual_conversation_payload = {}
        script.save(
            update_fields=[
                "scene",
                "dialogue",
                "timeline",
                "manual_conversation_payload",
                "updated_at",
            ]
        )

        return script

    @staticmethod
    def _get_script(content):
        try:
            return content.script
        except ContentScript.DoesNotExist:
            return None

    @staticmethod
    def _safe_list(value):
        if value is None:
            return []

        if isinstance(value, list):
            return value

        return []