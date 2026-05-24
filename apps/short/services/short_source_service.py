from apps.learning.services.learning_data_service import LearningDataService


class ShortSourceType:
    USEFUL_EXPRESSION = "useful_expression"
    VOCABULARY = "vocabulary"
    GRAMMAR = "grammar"


class ShortFormat:
    DAILY_EXPRESSION = "daily_expression"
    QUICK_WORD = "quick_word"
    COMMON_MISTAKE = "common_mistake"
    LEARNING_SHORT = "learning_short"


class ShortSourceService:
    @classmethod
    def list_sources(cls, content) -> dict:
        learning_payload = LearningDataService.get_payload_for_content(content)

        useful_expressions = learning_payload.get("useful_expressions") or []
        vocabulary = learning_payload.get("vocabulary") or []
        grammar_notes = learning_payload.get("grammar_notes") or []

        return {
            "useful_expressions": [
                cls._normalize_useful_expression_source(
                    item=item,
                    index=index,
                )
                for index, item in enumerate(useful_expressions)
            ],
            "vocabulary": [
                cls._normalize_vocabulary_source(
                    item=item,
                    index=index,
                )
                for index, item in enumerate(vocabulary)
            ],
            "grammar_notes": [
                cls._normalize_grammar_source(
                    item=item,
                    index=index,
                )
                for index, item in enumerate(grammar_notes)
            ],
        }

    @classmethod
    def get_source_payload(
        cls,
        content,
        source_type: str,
        source_index: int,
    ) -> dict:
        sources = cls.list_sources(content)

        if source_type == ShortSourceType.USEFUL_EXPRESSION:
            collection = sources["useful_expressions"]
        elif source_type == ShortSourceType.VOCABULARY:
            collection = sources["vocabulary"]
        elif source_type == ShortSourceType.GRAMMAR:
            collection = sources["grammar_notes"]
        else:
            raise ValueError(f"Invalid source_type: {source_type}")

        try:
            source_index = int(source_index)
        except (TypeError, ValueError):
            raise ValueError("source_index must be an integer.")

        if source_index < 0 or source_index >= len(collection):
            raise ValueError(
                f"source_index out of range for source_type={source_type}."
            )

        return collection[source_index]

    @classmethod
    def _normalize_useful_expression_source(cls, item: dict, index: int) -> dict:
        expression = _first_non_empty_str(
            item.get("expression"),
            item.get("label"),
            "I'm looking forward to...",
        )
        meaning = _first_non_empty_str(
            item.get("meaning"),
            "To feel excited about something in the future.",
        )

        hook = _first_non_empty_str(
            item.get("hook"),
            f"Use this phrase in real English: {expression}",
        )

        return cls._base_payload(
            item=item,
            index=index,
            source_type=ShortSourceType.USEFUL_EXPRESSION,
            default_shorts_format=ShortFormat.DAILY_EXPRESSION,
            label=expression,
            expression=expression,
            meaning=meaning,
            hook=hook,
            fallback_cta=f"Practice it out loud: {expression}",
        ) | {
            "when_to_use": _first_non_empty_str(
                item.get("when_to_use"),
                "Use it in everyday English when the situation feels natural.",
            ),
            "mini_dialogue": _mini_dialogue_from_item(item),
        }

    @classmethod
    def _normalize_vocabulary_source(cls, item: dict, index: int) -> dict:
        word = _first_non_empty_str(
            item.get("word"),
            item.get("expression"),
            item.get("label"),
            "look forward to",
        )
        meaning = _first_non_empty_str(
            item.get("meaning"),
            "A useful English word or phrase.",
        )

        hook = _first_non_empty_str(
            item.get("hook"),
            f"Do you know what '{word}' means?",
        )

        return cls._base_payload(
            item=item,
            index=index,
            source_type=ShortSourceType.VOCABULARY,
            default_shorts_format=ShortFormat.QUICK_WORD,
            label=word,
            expression=word,
            meaning=meaning,
            hook=hook,
            fallback_cta=f"Write one sentence with: {word}",
        ) | {
            "word": word,
            "simple_explanation": _first_non_empty_str(
                item.get("simple_explanation"),
                meaning,
            ),
        }

    @classmethod
    def _normalize_grammar_source(cls, item: dict, index: int) -> dict:
        pattern = _first_non_empty_str(
            item.get("title"),
            item.get("pattern"),
            item.get("expression"),
            item.get("label"),
            "How do I get to...?",
        )

        explanation = _first_non_empty_str(
            item.get("explanation"),
            item.get("meaning"),
            item.get("rule"),
            "A useful grammar pattern for daily English.",
        )

        wrong_example = _first_non_empty_str(
            item.get("wrong_example"),
            item.get("wrong"),
            "",
        )
        correct_example = _first_non_empty_str(
            item.get("correct_example"),
            item.get("correct"),
            "",
        )

        if wrong_example and correct_example:
            hook = _first_non_empty_str(
                item.get("hook"),
                f"Don't say: {wrong_example}",
            )
        else:
            hook = _first_non_empty_str(
                item.get("hook"),
                f"Use this grammar pattern: {pattern}",
            )

        return cls._base_payload(
            item=item,
            index=index,
            source_type=ShortSourceType.GRAMMAR,
            default_shorts_format=ShortFormat.COMMON_MISTAKE,
            label=pattern,
            expression=pattern,
            meaning=explanation,
            hook=hook,
            fallback_cta=f"Try one sentence with: {pattern}",
        ) | {
            "title": pattern,
            "rule": _first_non_empty_str(item.get("rule"), explanation),
            "wrong_example": wrong_example,
            "correct_example": correct_example,
            "simple_explanation": _first_non_empty_str(
                item.get("simple_explanation"),
                explanation,
            ),
        }

    @staticmethod
    def _base_payload(
        item: dict,
        index: int,
        source_type: str,
        default_shorts_format: str,
        label: str,
        expression: str,
        meaning: str,
        hook: str,
        fallback_cta: str,
    ) -> dict:
        examples = _examples_from_item(item)
        short_script = _short_script_from_item(
            item=item,
            expression=expression,
            meaning=meaning,
            hook=hook,
            examples=examples,
            fallback_cta=fallback_cta,
        )

        return {
            "source_type": source_type,
            "source_index": index,
            "type": item.get("type") or source_type,
            "shorts_format": item.get("shorts_format") or default_shorts_format,
            "level": item.get("level") or "A2",
            "label": label,
            "expression": expression,
            "meaning": meaning,
            "hook": hook,
            "examples": examples,
            "short_script": short_script,
            "video_hint": _video_hint_from_item(item),
            "raw": item,
        }


def _short_script_from_item(
    item: dict,
    expression: str,
    meaning: str,
    hook: str,
    examples: list[str],
    fallback_cta: str,
) -> dict:
    short_script = item.get("short_script")

    if not isinstance(short_script, dict):
        short_script = {}

    opening = _first_non_empty_str(
        short_script.get("opening"),
        short_script.get("hook"),
        hook,
    )

    teaching = _first_non_empty_str(
        short_script.get("teaching"),
        short_script.get("meaning"),
        short_script.get("explanation"),
        meaning,
    )

    cta = _first_non_empty_str(
        short_script.get("cta"),
        short_script.get("practice"),
        item.get("cta"),
        fallback_cta,
    )

    script_examples = short_script.get("examples")
    if not isinstance(script_examples, list) or not script_examples:
        script_examples = examples

    return {
        **short_script,
        "opening": opening,
        "teaching": teaching,
        "examples": [
            str(value).strip()
            for value in script_examples
            if str(value).strip()
        ][:3],
        "cta": cta,
    }


def _video_hint_from_item(item: dict) -> dict:
    video_hint = item.get("video_hint")

    if not isinstance(video_hint, dict):
        video_hint = {}

    return {
        "duration_seconds": _safe_int(
            video_hint.get("duration_seconds"),
            default=25,
            minimum=10,
            maximum=60,
        ),
        "subtitle_focus": _first_non_empty_str(
            video_hint.get("subtitle_focus"),
            item.get("expression"),
            item.get("word"),
            item.get("title"),
            "",
        ),
        "visual_idea": _first_non_empty_str(
            video_hint.get("visual_idea"),
            "clean educational card, large subtitles, simple visual focus",
        ),
    }


def _examples_from_item(item: dict) -> list[str]:
    examples = []

    example = item.get("example")
    if isinstance(example, str) and example.strip():
        examples.append(example.strip())

    item_examples = item.get("examples")
    if isinstance(item_examples, list):
        examples.extend(
            str(value).strip()
            for value in item_examples
            if str(value).strip()
        )

    short_script = item.get("short_script")
    if isinstance(short_script, dict):
        script_examples = short_script.get("examples")
        if isinstance(script_examples, list):
            examples.extend(
                str(value).strip()
                for value in script_examples
                if str(value).strip()
            )

    # order-preserving unique
    unique_examples = []
    seen = set()

    for value in examples:
        key = value.lower()
        if key in seen:
            continue

        seen.add(key)
        unique_examples.append(value)

    if not unique_examples:
        unique_examples = [
            "I'm looking forward to the weekend.",
            "She is looking forward to her new job.",
            "We are looking forward to meeting you.",
        ]

    return unique_examples[:3]


def _mini_dialogue_from_item(item: dict) -> list[dict]:
    mini_dialogue = item.get("mini_dialogue")

    if not isinstance(mini_dialogue, list):
        return []

    output = []

    for row in mini_dialogue[:4]:
        if not isinstance(row, dict):
            continue

        speaker = _first_non_empty_str(row.get("speaker"), "A")
        text = _first_non_empty_str(row.get("text"), "")

        if not text:
            continue

        output.append(
            {
                "speaker": speaker,
                "text": text,
            }
        )

    return output


def _first_non_empty_str(*values) -> str:
    for value in values:
        if value is None:
            continue

        value = str(value).strip()
        if value:
            return value

    return ""


def _safe_int(value, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(value)
    except (TypeError, ValueError):
        value = default

    return max(minimum, min(value, maximum))