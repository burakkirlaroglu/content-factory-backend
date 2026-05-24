# apps/publishing/services/metadata_service.py

from apps.learning.services.learning_data_service import LearningDataService
from apps.scripts.services.script_data_service import ScriptDataService


class MetadataService:
    @staticmethod
    def generate(content):
        script_payload = ScriptDataService.get_payload_for_content(content)
        dialogue = script_payload.get("dialogue") or []

        transcript = ""

        for item in dialogue:
            if not isinstance(item, dict):
                continue

            speaker = item.get("speaker", "")
            text = item.get("text", "")
            transcript += f"{speaker}: {text}\n"

        learning_payload = LearningDataService.get_payload_for_content(content)

        vocabulary = learning_payload["vocabulary"]
        grammar_notes = learning_payload["grammar_notes"]
        useful_expressions = learning_payload["useful_expressions"]

        return {
            "youtube_title": (
                f"{content.title} | "
                f"{content.level} {content.language.title()} Conversation"
            ),
            "youtube_description": f"""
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
""".strip(),
            "youtube_tags": [
                content.language,
                "language learning",
                "conversation",
                content.level,
                content.topic,
            ],
        }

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