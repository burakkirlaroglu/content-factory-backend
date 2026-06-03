# apps/publishing/services/metadata_service.py
# sonra apps/exports/services/metadata_service.py olabilir

from apps.learning.services.learning_data_service import LearningDataService
from apps.scripts.services.script_data_service import ScriptDataService


class MetadataService:
    @staticmethod
    def generate(content):
        script_payload = ScriptDataService.get_payload_for_content(content)
        dialogue = script_payload.get("dialogue") or []

        transcript = MetadataService._build_transcript(dialogue)
        learning_payload = LearningDataService.get_payload_for_content(content)

        vocabulary = learning_payload.get("vocabulary") or []
        grammar_notes = learning_payload.get("grammar_notes") or []
        useful_expressions = learning_payload.get("useful_expressions") or []

        return {
            "title": MetadataService._build_title(content),
            "description": MetadataService._build_description(
                content=content,
                transcript=transcript,
                vocabulary=vocabulary,
                useful_expressions=useful_expressions,
                grammar_notes=grammar_notes,
            ),
            "tags": MetadataService._build_tags(content),
        }

    @staticmethod
    def _build_title(content):
        return (
            f"{content.title} | "
            f"{content.level} {content.language.title()} Conversation"
        )

    @staticmethod
    def _build_tags(content):
        return [
            content.language,
            "language learning",
            "conversation",
            content.level,
            content.topic,
        ]

    @staticmethod
    def _build_transcript(dialogue):
        lines = []

        for item in dialogue:
            if not isinstance(item, dict):
                continue

            speaker = item.get("speaker", "")
            text = item.get("text", "")

            if not text:
                continue

            if speaker:
                lines.append(f"{speaker}: {text}")
            else:
                lines.append(text)

        return "\n".join(lines)

    @staticmethod
    def _build_description(
        *,
        content,
        transcript,
        vocabulary,
        useful_expressions,
        grammar_notes,
    ):
        return f"""
Learn {content.language} with a natural conversation.

Topic: {content.topic}

Full Transcript:
{transcript}

Vocabulary:
{MetadataService._format_vocabulary(vocabulary)}

Useful Expressions:
{MetadataService._format_expressions(useful_expressions)}

Grammar Notes:
{MetadataService._format_grammar(grammar_notes)}
""".strip()

    @staticmethod
    def _format_vocabulary(items):
        if not items:
            return "Vocabulary notes will be added soon."

        lines = []

        for item in items[:8]:
            word = item.get("word", "")
            part_of_speech = item.get("part_of_speech", "")
            meaning = item.get("meaning", "")
            example = item.get("example", "")

            title = word

            if part_of_speech:
                title = f"{word} ({part_of_speech})"

            lines.append(f"- {title}: {meaning}")

            if example:
                lines.append(f"  Example: {example}")

        return "\n".join(lines)

    @staticmethod
    def _format_expressions(items):
        if not items:
            return "Useful expressions will be added soon."

        lines = []

        for item in items[:8]:
            expression = item.get("expression", "")
            meaning = item.get("meaning", "")
            example = item.get("example", "")

            lines.append(f"- {expression}: {meaning}")

            if example:
                lines.append(f"  Example: {example}")

        return "\n".join(lines)

    @staticmethod
    def _format_grammar(items):
        if not items:
            return "Grammar notes will be added soon."

        lines = []

        for item in items[:6]:
            title = item.get("title") or item.get("pattern") or ""
            explanation = item.get("explanation", "")

            lines.append(f"- {title}: {explanation}")

            examples = item.get("examples") or []

            if isinstance(examples, list):
                for example in examples[:2]:
                    if isinstance(example, str) and example.strip():
                        lines.append(f"  Example: {example.strip()}")

        return "\n".join(lines)