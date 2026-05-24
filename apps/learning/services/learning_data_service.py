# apps/learning/services/learning_data_service.py

from apps.learning.models import ContentLearningData


class LearningDataService:
    """
    Canonical learning data access layer.

    Source of truth:
    - ContentLearningData.vocabulary
    - ContentLearningData.grammar_notes
    - ContentLearningData.useful_expressions

    This service must not read/write legacy Content learning fields.
    """

    @classmethod
    def get_payload_for_content(cls, content) -> dict:
        learning_data = cls._get_learning_data(content)

        if learning_data is None:
            return {
                "vocabulary": [],
                "grammar_notes": [],
                "useful_expressions": [],
            }

        return {
            "vocabulary": cls._safe_list(learning_data.vocabulary),
            "grammar_notes": cls._safe_list(learning_data.grammar_notes),
            "useful_expressions": cls._safe_list(
                learning_data.useful_expressions
            ),
        }

    @classmethod
    def update_for_content(
        cls,
        *,
        content,
        vocabulary=None,
        grammar_notes=None,
        useful_expressions=None,
    ):
        learning_data, _ = ContentLearningData.objects.get_or_create(
            content=content,
        )

        update_fields = []

        if vocabulary is not None:
            learning_data.vocabulary = cls._safe_list(vocabulary)
            update_fields.append("vocabulary")

        if grammar_notes is not None:
            learning_data.grammar_notes = cls._safe_list(grammar_notes)
            update_fields.append("grammar_notes")

        if useful_expressions is not None:
            learning_data.useful_expressions = cls._safe_list(useful_expressions)
            update_fields.append("useful_expressions")

        if update_fields:
            update_fields.append("updated_at")
            learning_data.save(update_fields=update_fields)

        return learning_data

    @classmethod
    def clear_for_content(cls, content):
        learning_data, _ = ContentLearningData.objects.get_or_create(
            content=content,
        )

        learning_data.vocabulary = []
        learning_data.grammar_notes = []
        learning_data.useful_expressions = []
        learning_data.save(
            update_fields=[
                "vocabulary",
                "grammar_notes",
                "useful_expressions",
                "updated_at",
            ]
        )

        return learning_data

    @staticmethod
    def _get_learning_data(content):
        try:
            return content.learning_data
        except ContentLearningData.DoesNotExist:
            return None

    @staticmethod
    def _safe_list(value):
        if value is None:
            return []

        if isinstance(value, list):
            return value

        return []