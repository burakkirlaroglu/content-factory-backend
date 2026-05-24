from apps.learning.services.learning_data_service import LearningDataService
from apps.short.services.short_source_service import (
    ShortFormat,
    ShortSourceService,
    ShortSourceType,
)


class MockShortGeneratorService:
    """
    AI kullanmadan Content içindeki mevcut learning alanlarından
    short script/segment üretir.

    Yeni formatı destekler:
    - hook
    - shorts_format
    - short_script
    - video_hint
    - wrong_example / correct_example
    - cta

    Eski formatı da destekler:
    - expression / word / title
    - meaning / explanation
    - example / examples
    """

    @classmethod
    def generate(
        cls,
        content,
        short_type: str,
        language_code: str,
        duration_seconds: int,
        source_payload: dict | None = None,
    ):
        duration_seconds = cls._normalize_duration_seconds(duration_seconds)

        if source_payload:
            source = cls._source_from_payload(source_payload)
        else:
            source = cls._pick_source(
                content=content,
                short_type=short_type,
            )

        expression = source["expression"]

        title = cls._build_title(
            short_type=short_type,
            expression=expression,
            source=source,
        )

        script = cls._build_script(
            short_type=short_type,
            language_code=language_code,
            duration_seconds=duration_seconds,
            source=source,
            source_payload=source_payload,
        )

        segments = cls._build_segments(
            source=source,
            short_type=short_type,
            duration_seconds=duration_seconds,
        )

        return {
            "title": title,
            "script": script,
            "segments": segments,
        }

    @classmethod
    def _source_from_payload(cls, source_payload: dict) -> dict:
        raw = source_payload.get("raw")
        if not isinstance(raw, dict):
            raw = {}

        expression = _first_non_empty_str(
            source_payload.get("expression"),
            source_payload.get("label"),
            raw.get("expression"),
            raw.get("word"),
            raw.get("title"),
            "I'm looking forward to...",
        )

        meaning = _first_non_empty_str(
            source_payload.get("meaning"),
            raw.get("meaning"),
            raw.get("explanation"),
            "To feel excited about something in the future.",
        )

        hook = _first_non_empty_str(
            source_payload.get("hook"),
            raw.get("hook"),
            f"Use this phrase in English: {expression}",
        )

        examples = source_payload.get("examples") or _examples_from_item(raw)

        if not examples:
            examples = [
                "I'm looking forward to the weekend.",
                "She is looking forward to her new job.",
                "We are looking forward to meeting you.",
            ]

        short_script = source_payload.get("short_script")
        if not isinstance(short_script, dict):
            short_script = raw.get("short_script") if isinstance(raw.get("short_script"), dict) else {}

        video_hint = source_payload.get("video_hint")
        if not isinstance(video_hint, dict):
            video_hint = raw.get("video_hint") if isinstance(raw.get("video_hint"), dict) else {}

        return {
            "source_type": source_payload.get("source_type") or "",
            "source_index": source_payload.get("source_index"),
            "type": source_payload.get("type") or "",
            "shorts_format": source_payload.get("shorts_format") or ShortFormat.LEARNING_SHORT,
            "level": source_payload.get("level") or "A2",
            "label": source_payload.get("label") or expression,
            "expression": expression,
            "meaning": meaning,
            "hook": hook,
            "examples": [str(value).strip() for value in examples if str(value).strip()][:3],
            "short_script": short_script,
            "video_hint": video_hint,
            "word": source_payload.get("word") or raw.get("word") or "",
            "title": source_payload.get("title") or raw.get("title") or "",
            "rule": source_payload.get("rule") or raw.get("rule") or "",
            "wrong_example": source_payload.get("wrong_example") or raw.get("wrong_example") or "",
            "correct_example": source_payload.get("correct_example") or raw.get("correct_example") or "",
            "when_to_use": source_payload.get("when_to_use") or raw.get("when_to_use") or "",
            "mini_dialogue": source_payload.get("mini_dialogue") or raw.get("mini_dialogue") or [],
            "raw": raw,
        }

    @classmethod
    def _pick_source(cls, content, short_type: str) -> dict:
        sources = ShortSourceService.list_sources(content)

        if short_type in [
            "daily_expression",
            "useful_expression",
        ] and sources["useful_expressions"]:
            return cls._source_from_payload(sources["useful_expressions"][0])

        if short_type == "vocabulary" and sources["vocabulary"]:
            return cls._source_from_payload(sources["vocabulary"][0])

        if short_type == "grammar" and sources["grammar_notes"]:
            return cls._source_from_payload(sources["grammar_notes"][0])

        return cls._fallback_source()

    @staticmethod
    def _fallback_source() -> dict:
        expression = "I'm looking forward to..."
        meaning = "To feel excited about something that will happen in the future."

        return {
            "source_type": "",
            "source_index": None,
            "type": "expression",
            "shorts_format": ShortFormat.DAILY_EXPRESSION,
            "level": "A2",
            "label": expression,
            "expression": expression,
            "meaning": meaning,
            "hook": "Use this phrase when you are excited about the future.",
            "examples": [
                "I'm looking forward to the weekend.",
                "She is looking forward to her new job.",
                "We are looking forward to meeting you.",
            ],
            "short_script": {
                "opening": "Use this phrase when you are excited about the future.",
                "teaching": "Say: I'm looking forward to...",
                "examples": [
                    "I'm looking forward to the weekend.",
                    "She is looking forward to her new job.",
                    "We are looking forward to meeting you.",
                ],
                "cta": "Write one sentence with: I'm looking forward to...",
            },
            "video_hint": {
                "duration_seconds": 25,
                "subtitle_focus": expression,
                "visual_idea": "simple English learning card",
            },
            "word": "",
            "title": "",
            "rule": "",
            "wrong_example": "",
            "correct_example": "",
            "when_to_use": "",
            "mini_dialogue": [],
            "raw": {},
        }

    @classmethod
    def _build_script(
        cls,
        short_type: str,
        language_code: str,
        duration_seconds: int,
        source: dict,
        source_payload: dict | None,
    ) -> dict:
        short_script = source.get("short_script") or {}
        video_hint = source.get("video_hint") or {}

        return {
            "format": "learning_short",
            "version": 2,
            "language_code": language_code,
            "short_type": short_type,
            "source_type": source.get("source_type") or "",
            "source_index": source.get("source_index"),
            "shorts_format": source.get("shorts_format") or ShortFormat.LEARNING_SHORT,
            "level": source.get("level") or "A2",
            "hook": source.get("hook") or "",
            "expression": source.get("expression") or "",
            "meaning": source.get("meaning") or "",
            "examples": source.get("examples") or [],
            "wrong_example": source.get("wrong_example") or "",
            "correct_example": source.get("correct_example") or "",
            "rule": source.get("rule") or "",
            "when_to_use": source.get("when_to_use") or "",
            "mini_dialogue": source.get("mini_dialogue") or [],
            "short_script": short_script,
            "video_hint": video_hint,
            "practice": _first_non_empty_str(
                short_script.get("cta") if isinstance(short_script, dict) else "",
                f"Write one sentence with: {source.get('expression')}",
            ),
            "duration_seconds": duration_seconds,
            "source": source_payload or {},
        }

    @classmethod
    def _build_title(
        cls,
        short_type: str,
        expression: str,
        source: dict,
    ) -> str:
        label_map = {
            "daily_expression": "Daily English Expression",
            "useful_expression": "Useful English Expression",
            "vocabulary": "Daily English Word",
            "grammar": "Quick Grammar Tip",
        }

        label = label_map.get(short_type, "Daily English Short")

        hook = source.get("hook") or ""
        wrong_example = source.get("wrong_example") or ""
        correct_example = source.get("correct_example") or ""

        if short_type == "grammar" and wrong_example and correct_example:
            return f"{label}: Don't say “{_shorten(wrong_example, 50)}”"

        if hook:
            return f"{label}: {_shorten(hook, 70)}"

        return f"{label}: {_shorten(expression, 80)}"

    @classmethod
    def _build_segments(
        cls,
        source: dict,
        short_type: str,
        duration_seconds: int,
    ):
        duration_seconds = cls._normalize_duration_seconds(duration_seconds)

        shorts_format = source.get("shorts_format") or ShortFormat.LEARNING_SHORT

        if shorts_format == ShortFormat.COMMON_MISTAKE or short_type == "grammar":
            raw_segments = cls._build_common_mistake_segments(source)

        elif shorts_format == ShortFormat.QUICK_WORD or short_type == "vocabulary":
            raw_segments = cls._build_quick_word_segments(source)

        else:
            raw_segments = cls._build_daily_expression_segments(source)

        return cls._scale_and_index_segments(
            raw_segments=raw_segments,
            duration_seconds=duration_seconds,
        )

    @staticmethod
    def _build_daily_expression_segments(source: dict) -> list[dict]:
        expression = source["expression"]
        meaning = source["meaning"]
        examples = source["examples"]
        hook = source["hook"]

        short_script = source.get("short_script") or {}

        opening = _first_non_empty_str(
            short_script.get("opening"),
            hook,
            f"Use this phrase: {expression}",
        )
        teaching = _first_non_empty_str(
            short_script.get("teaching"),
            f"Say: {expression}",
        )
        script_meaning = _first_non_empty_str(
            short_script.get("meaning"),
            meaning,
        )
        cta = _first_non_empty_str(
            short_script.get("cta"),
            f"Practice it out loud: {expression}",
        )

        return [
            {
                "kind": "hook",
                "title": "Stop scrolling",
                "body": _shorten(opening, 120),
                "duration": 4,
            },
            {
                "kind": "expression",
                "title": "Say this",
                "body": _shorten(teaching, 120),
                "duration": 5,
            },
            {
                "kind": "meaning",
                "title": "Meaning",
                "body": _shorten(script_meaning, 130),
                "duration": 5,
            },
            {
                "kind": "example",
                "title": "Example",
                "body": _format_examples(examples, limit=2),
                "duration": 8,
            },
            {
                "kind": "practice",
                "title": "Your turn",
                "body": _shorten(cta, 120),
                "duration": 5,
            },
        ]

    @staticmethod
    def _build_quick_word_segments(source: dict) -> list[dict]:
        word = source.get("word") or source["expression"]
        meaning = source["meaning"]
        examples = source["examples"]
        hook = source["hook"]

        short_script = source.get("short_script") or {}

        opening = _first_non_empty_str(
            short_script.get("opening"),
            hook,
            f"Do you know this word: {word}?",
        )
        teaching = _first_non_empty_str(
            short_script.get("teaching"),
            source.get("simple_explanation"),
            meaning,
        )
        cta = _first_non_empty_str(
            short_script.get("cta"),
            f"Write one sentence with: {word}",
        )

        return [
            {
                "kind": "hook",
                "title": "Quick word",
                "body": _shorten(opening, 120),
                "duration": 4,
            },
            {
                "kind": "word",
                "title": "Word",
                "body": _shorten(word, 90),
                "duration": 4,
            },
            {
                "kind": "meaning",
                "title": "Meaning",
                "body": _shorten(teaching, 140),
                "duration": 6,
            },
            {
                "kind": "example",
                "title": "Example",
                "body": _format_examples(examples, limit=2),
                "duration": 8,
            },
            {
                "kind": "practice",
                "title": "Your turn",
                "body": _shorten(cta, 120),
                "duration": 5,
            },
        ]

    @staticmethod
    def _build_common_mistake_segments(source: dict) -> list[dict]:
        expression = source["expression"]
        meaning = source["meaning"]
        examples = source["examples"]
        hook = source["hook"]

        wrong_example = source.get("wrong_example") or ""
        correct_example = source.get("correct_example") or ""
        rule = source.get("rule") or meaning

        short_script = source.get("short_script") or {}

        opening = _first_non_empty_str(
            short_script.get("opening"),
            hook,
            f"Don't make this English mistake: {expression}",
        )

        correction = _first_non_empty_str(
            short_script.get("correction"),
            (
                f"Say: {correct_example}"
                if correct_example
                else f"Use: {expression}"
            ),
        )

        teaching = _first_non_empty_str(
            short_script.get("teaching"),
            rule,
            meaning,
        )

        cta = _first_non_empty_str(
            short_script.get("cta"),
            f"Try one sentence with: {expression}",
        )

        segments = [
            {
                "kind": "hook",
                "title": "Common mistake",
                "body": _shorten(opening, 130),
                "duration": 4,
            }
        ]

        if wrong_example and correct_example:
            segments.append(
                {
                    "kind": "correction",
                    "title": "Not this",
                    "body": f"❌ {_shorten(wrong_example, 80)}\n✅ {_shorten(correct_example, 80)}",
                    "duration": 7,
                }
            )
        else:
            segments.append(
                {
                    "kind": "correction",
                    "title": "Say this",
                    "body": _shorten(correction, 130),
                    "duration": 6,
                }
            )

        segments.extend(
            [
                {
                    "kind": "rule",
                    "title": "Rule",
                    "body": _shorten(teaching, 150),
                    "duration": 7,
                },
                {
                    "kind": "example",
                    "title": "Example",
                    "body": _format_examples(examples, limit=2),
                    "duration": 7,
                },
                {
                    "kind": "practice",
                    "title": "Your turn",
                    "body": _shorten(cta, 120),
                    "duration": 5,
                },
            ]
        )

        return segments

    @staticmethod
    def _scale_and_index_segments(
        raw_segments: list[dict],
        duration_seconds: int,
    ):
        total = sum(int(item["duration"]) for item in raw_segments)

        if total <= 0:
            raise ValueError("Total segment duration must be greater than zero.")

        if total == duration_seconds:
            return cls_indexed_segments(raw_segments)

        scale = duration_seconds / total

        adjusted = []
        for item in raw_segments:
            new_item = item.copy()
            new_item["duration"] = max(2, round(int(item["duration"]) * scale))
            adjusted.append(new_item)

        adjusted_total = sum(int(item["duration"]) for item in adjusted)
        adjusted[-1]["duration"] += duration_seconds - adjusted_total

        if adjusted[-1]["duration"] <= 0:
            adjusted[-1]["duration"] = 1

        return cls_indexed_segments(adjusted)

    @staticmethod
    def _normalize_duration_seconds(duration_seconds: int) -> int:
        try:
            duration_seconds = int(duration_seconds)
        except (TypeError, ValueError):
            duration_seconds = 20

        return max(10, min(duration_seconds, 60))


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

    unique_examples = []
    seen = set()

    for value in examples:
        key = value.lower()
        if key in seen:
            continue

        seen.add(key)
        unique_examples.append(value)

    return unique_examples[:3]


def _format_examples(examples: list[str], limit: int = 2) -> str:
    examples = [
        str(example).strip()
        for example in examples
        if str(example).strip()
    ][:limit]

    if not examples:
        return "Make your own sentence."

    if len(examples) == 1:
        return examples[0]

    return "\n".join(
        f"{index + 1}. {example}"
        for index, example in enumerate(examples)
    )


def _first_non_empty_str(*values) -> str:
    for value in values:
        if value is None:
            continue

        value = str(value).strip()
        if value:
            return value

    return ""


def _shorten(text: str, limit: int) -> str:
    text = str(text or "").strip()

    if len(text) <= limit:
        return text

    return text[: limit - 3].rstrip() + "..."


def cls_indexed_segments(segments):
    start = 0
    output = []

    for index, item in enumerate(segments):
        duration = int(item["duration"])
        end = start + duration

        output.append(
            {
                "index": index,
                "kind": item["kind"],
                "title": item["title"],
                "body": item["body"],
                "start": start,
                "end": end,
                "duration": duration,
            }
        )

        start = end

    return output