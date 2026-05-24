from apps.content.models import Content
from apps.learning.services.learning_data_service import LearningDataService
from apps.scripts.models import ContentScript
from apps.scripts.services.script_data_service import ScriptDataService


class ManualConversationValidationError(Exception):
    pass


class ManualConversationService:
    """
    Manuel gönderilen conversation payload'unu doğrular,
    normalize eder ve Content objesine uygular.

    Bu servis AI script generation kısmını bypass eder.
    """

    REQUIRED_TOP_LEVEL_FIELDS = (
        "scene",
        "dialogue",
        "vocabulary",
        "grammar_notes",
        "useful_expressions",
    )

    REQUIRED_DIALOGUE_FIELDS = (
        "speaker",
        "text",
        "emotion",
        "pause_after_seconds",
    )

    @classmethod
    def apply_to_content(cls, content: Content, payload: dict) -> Content:
        validated_payload = cls.validate(payload)

        content.status = "manual_conversation_ready"
        content.error_message = None
        content.save(
            update_fields=[
                "status",
                "error_message",
                "updated_at",
            ]
        )

        ScriptDataService.update_for_content(
            content=content,
            scene=validated_payload["scene"],
            dialogue=validated_payload["dialogue"],
            manual_conversation_payload=validated_payload,
            source_type=ContentScript.SourceType.MANUAL,
        )

        LearningDataService.update_for_content(
            content=content,
            vocabulary=validated_payload["vocabulary"],
            grammar_notes=validated_payload["grammar_notes"],
            useful_expressions=validated_payload["useful_expressions"],
        )

        return content

    @classmethod
    def validate(cls, payload: dict) -> dict:
        if not isinstance(payload, dict):
            raise ManualConversationValidationError(
                "Payload must be a JSON object."
            )

        for field in cls.REQUIRED_TOP_LEVEL_FIELDS:
            if field not in payload:
                raise ManualConversationValidationError(
                    f"Missing required field: {field}"
                )

        cls._validate_scene(payload.get("scene"))
        cls._validate_dialogue(payload.get("dialogue"))
        cls._validate_list_field(payload.get("vocabulary"), "vocabulary")
        cls._validate_list_field(payload.get("grammar_notes"), "grammar_notes")
        cls._validate_list_field(
            payload.get("useful_expressions"),
            "useful_expressions",
        )

        return cls.normalize(payload)

    @classmethod
    def normalize(cls, payload: dict) -> dict:
        normalized_dialogue = []

        for item in payload["dialogue"]:
            normalized_dialogue.append(
                {
                    "speaker": str(item.get("speaker", "")).strip(),
                    "text": str(item.get("text", "")).strip(),
                    "emotion": str(item.get("emotion", "neutral")).strip() or "neutral",
                    "pause_after_seconds": cls._safe_float(
                        item.get("pause_after_seconds", 0.6),
                        default=0.6,
                    ),
                }
            )

        return {
            "scene": str(payload["scene"]).strip(),
            "dialogue": normalized_dialogue,
            "vocabulary": payload.get("vocabulary") or [],
            "grammar_notes": payload.get("grammar_notes") or [],
            "useful_expressions": payload.get("useful_expressions") or [],
        }

    @classmethod
    def _validate_scene(cls, scene):
        if not isinstance(scene, str) or not scene.strip():
            raise ManualConversationValidationError(
                "scene must be a non-empty string."
            )

    @classmethod
    def _validate_dialogue(cls, dialogue):
        if not isinstance(dialogue, list):
            raise ManualConversationValidationError(
                "dialogue must be a list."
            )

        if len(dialogue) < 2:
            raise ManualConversationValidationError(
                "dialogue must contain at least 2 items."
            )

        for index, item in enumerate(dialogue):
            if not isinstance(item, dict):
                raise ManualConversationValidationError(
                    f"dialogue[{index}] must be an object."
                )

            for field in cls.REQUIRED_DIALOGUE_FIELDS:
                if field not in item:
                    raise ManualConversationValidationError(
                        f"dialogue[{index}] missing field: {field}"
                    )

            if not str(item.get("speaker", "")).strip():
                raise ManualConversationValidationError(
                    f"dialogue[{index}].speaker cannot be empty."
                )

            if not str(item.get("text", "")).strip():
                raise ManualConversationValidationError(
                    f"dialogue[{index}].text cannot be empty."
                )

    @classmethod
    def _validate_list_field(cls, value, field_name: str):
        if not isinstance(value, list):
            raise ManualConversationValidationError(
                f"{field_name} must be a list."
            )

    @classmethod
    def _safe_float(cls, value, default: float) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return default