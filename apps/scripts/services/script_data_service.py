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

    This service intentionally does not read/write legacy Content script fields.

    Compatibility note:
    Some views may still call get_or_create_for_content().
    That method returns the canonical ContentScript instance and creates
    an empty one if it does not exist.
    """

    @classmethod
    def get_or_create_for_content(cls, content):
        """
        Return the canonical ContentScript instance for a content item.

        This does not sync from legacy Content fields.
        If no script exists yet, an empty canonical row is created.
        """

        script, _ = ContentScript.objects.get_or_create(
            content=content,
            defaults=cls._build_default_model_values(content),
        )

        return script

    @classmethod
    def get_payload_for_content(cls, content) -> dict:
        """
        Return a safe dict payload for frontend/API responses.
        """

        script = cls._get_script(content)

        if script is None:
            return cls._build_default_payload()

        return cls._serialize_script(script)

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
        """
        Create/update canonical script fields for a content item.

        Only fields explicitly passed as non-None are updated.
        Empty scene/source_type values are allowed and normalized.
        """

        script = cls.get_or_create_for_content(content)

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
            script.source_type = source_type or cls._resolve_source_type(content)
            update_fields.append("source_type")

        cls._save_if_needed(script, update_fields)

        return script

    @classmethod
    def clear_for_content(cls, content):
        """
        Clear canonical script fields for a content item.
        """

        script = cls.get_or_create_for_content(content)

        update_fields = []

        script.scene = ""
        update_fields.append("scene")

        script.dialogue = []
        update_fields.append("dialogue")

        script.timeline = []
        update_fields.append("timeline")

        script.manual_conversation_payload = {}
        update_fields.append("manual_conversation_payload")

        if hasattr(script, "source_type"):
            script.source_type = cls._resolve_source_type(content)
            update_fields.append("source_type")

        cls._save_if_needed(script, update_fields)

        return script

    @classmethod
    def _get_script(cls, content):
        try:
            return content.script
        except ContentScript.DoesNotExist:
            return None

    @classmethod
    def _build_default_payload(cls) -> dict:
        return {
            "scene": "",
            "dialogue": [],
            "timeline": [],
            "manual_conversation_payload": None,
        }

    @classmethod
    def _build_default_model_values(cls, content) -> dict:
        defaults = {
            "scene": "",
            "dialogue": [],
            "timeline": [],
            "manual_conversation_payload": {},
        }

        model_fields = {
            field.name
            for field in ContentScript._meta.get_fields()
            if hasattr(field, "name")
        }

        if "source_type" in model_fields:
            defaults["source_type"] = cls._resolve_source_type(content)

        return defaults

    @classmethod
    def _serialize_script(cls, script) -> dict:
        return {
            "scene": script.scene or "",
            "dialogue": cls._safe_list(script.dialogue),
            "timeline": cls._safe_list(script.timeline),
            "manual_conversation_payload": script.manual_conversation_payload,
        }

    @staticmethod
    def _safe_list(value):
        if value is None:
            return []

        if isinstance(value, list):
            return value

        return []

    @staticmethod
    def _resolve_source_type(content):
        pipeline_type = getattr(content, "pipeline_type", "")

        if pipeline_type == "manual_conversation":
            return "manual"

        if pipeline_type == "full_auto":
            return "ai"

        return "mock"

    @staticmethod
    def _save_if_needed(script, update_fields):
        if not update_fields:
            return

        if hasattr(script, "updated_at"):
            update_fields.append("updated_at")

        script.save(update_fields=update_fields)