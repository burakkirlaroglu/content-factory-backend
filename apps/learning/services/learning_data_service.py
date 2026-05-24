from __future__ import annotations

from typing import Any

from apps.content.models import Content
from apps.learning.models import ContentLearningData


class LearningDataService:
    """
    Content'e ait learning datasının tek okuma/yazma noktası.

    Geçiş döneminde eski Content alanlarını da senkron tutar:
    - content.vocabulary
    - content.grammar_notes
    - content.useful_expressions

    Final hedef:
    - ContentLearningData.vocabulary
    - ContentLearningData.grammar_notes
    - ContentLearningData.useful_expressions
    """

    @classmethod
    def get_or_create_for_content(cls, content: Content) -> ContentLearningData:
        learning_data, _ = ContentLearningData.objects.get_or_create(
            content=content,
            defaults={
                "vocabulary": cls._safe_list(getattr(content, "vocabulary", None)),
                "grammar_notes": cls._safe_list(
                    getattr(content, "grammar_notes", None)
                ),
                "useful_expressions": cls._safe_list(
                    getattr(content, "useful_expressions", None)
                ),
            },
        )

        return learning_data

    @classmethod
    def get_payload_for_content(cls, content: Content) -> dict[str, list[Any]]:
        learning_data = cls.get_or_create_for_content(content)

        return {
            "vocabulary": cls._safe_list(learning_data.vocabulary),
            "grammar_notes": cls._safe_list(learning_data.grammar_notes),
            "useful_expressions": cls._safe_list(learning_data.useful_expressions),
        }

    @classmethod
    def clear_for_content(
        cls,
        content: Content,
        sync_legacy_content_fields: bool = True,
    ) -> ContentLearningData:
        return cls.update_for_content(
            content=content,
            vocabulary=[],
            grammar_notes=[],
            useful_expressions=[],
            sync_legacy_content_fields=sync_legacy_content_fields,
        )

    @classmethod
    def update_for_content(
        cls,
        content: Content,
        vocabulary: list[dict[str, Any]] | None = None,
        grammar_notes: list[dict[str, Any]] | None = None,
        useful_expressions: list[dict[str, Any]] | None = None,
        sync_legacy_content_fields: bool = True,
    ) -> ContentLearningData:
        learning_data = cls.get_or_create_for_content(content)

        update_fields = ["updated_at"]

        if vocabulary is not None:
            learning_data.vocabulary = cls._safe_list(vocabulary)
            update_fields.append("vocabulary")

        if grammar_notes is not None:
            learning_data.grammar_notes = cls._safe_list(grammar_notes)
            update_fields.append("grammar_notes")

        if useful_expressions is not None:
            learning_data.useful_expressions = cls._safe_list(useful_expressions)
            update_fields.append("useful_expressions")

        learning_data.save(update_fields=update_fields)

        if sync_legacy_content_fields:
            cls._sync_legacy_content_fields(
                content=content,
                vocabulary=vocabulary,
                grammar_notes=grammar_notes,
                useful_expressions=useful_expressions,
            )

        return learning_data

    @classmethod
    def _sync_legacy_content_fields(
        cls,
        content: Content,
        vocabulary: list[dict[str, Any]] | None = None,
        grammar_notes: list[dict[str, Any]] | None = None,
        useful_expressions: list[dict[str, Any]] | None = None,
    ) -> None:
        update_fields = ["updated_at"]

        if vocabulary is not None and hasattr(content, "vocabulary"):
            content.vocabulary = cls._safe_list(vocabulary)
            update_fields.append("vocabulary")

        if grammar_notes is not None and hasattr(content, "grammar_notes"):
            content.grammar_notes = cls._safe_list(grammar_notes)
            update_fields.append("grammar_notes")

        if useful_expressions is not None and hasattr(content, "useful_expressions"):
            content.useful_expressions = cls._safe_list(useful_expressions)
            update_fields.append("useful_expressions")

        if len(update_fields) > 1:
            content.save(update_fields=update_fields)

    @staticmethod
    def _safe_list(value: Any) -> list[Any]:
        if isinstance(value, list):
            return value

        return []