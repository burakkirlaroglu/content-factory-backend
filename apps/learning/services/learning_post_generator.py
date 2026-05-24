from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.db import transaction

from apps.content.models import Content
from apps.learning.models import ContentLearningData, ContentLearningPost


@dataclass(frozen=True)
class LearningPostDraft:
    post_type: str
    language_code: str
    title: str
    body: str
    source_key: str
    extra: dict[str, Any]


class LearningPostGenerator:
    FORMAT_VERSION = "v1"

    MAX_USEFUL_EXPRESSION_POSTS = 3
    MAX_VOCABULARY_POSTS = 5
    MAX_GRAMMAR_POSTS = 3

    DEFAULT_STATUS = ContentLearningPost.Status.READY

    def generate_for_content(
        self,
        content: Content,
        language_code: str = "en",
        regenerate: bool = False,
    ) -> list[ContentLearningPost]:
        language_code = self._normalize_language_code(language_code)

        learning_data = self._get_learning_data(content)

        drafts = self.build_drafts(
            content=content,
            learning_data=learning_data,
            language_code=language_code,
        )

        if not drafts:
            return []

        posts: list[ContentLearningPost] = []

        with transaction.atomic():
            for draft in drafts:
                post = self._persist_draft(
                    content=content,
                    draft=draft,
                    regenerate=regenerate,
                )

                if post is not None:
                    posts.append(post)

        return posts

    def build_drafts(
        self,
        content: Content,
        learning_data: ContentLearningData,
        language_code: str = "en",
    ) -> list[LearningPostDraft]:
        language_code = self._normalize_language_code(language_code)

        drafts: list[LearningPostDraft] = []

        drafts.extend(
            self._build_useful_expression_drafts(
                learning_data=learning_data,
                language_code=language_code,
            )
        )

        drafts.extend(
            self._build_vocabulary_drafts(
                learning_data=learning_data,
                language_code=language_code,
            )
        )

        drafts.extend(
            self._build_grammar_drafts(
                learning_data=learning_data,
                language_code=language_code,
            )
        )

        return drafts

    def _get_learning_data(self, content: Content) -> ContentLearningData:
        learning_data, _ = ContentLearningData.objects.get_or_create(
            content=content,
            defaults={
                "vocabulary": self._safe_list(getattr(content, "vocabulary", [])),
                "grammar_notes": self._safe_list(getattr(content, "grammar_notes", [])),
                "useful_expressions": self._safe_list(
                    getattr(content, "useful_expressions", [])
                ),
            },
        )

        return learning_data

    # ------------------------------------------------------------------
    # Useful Expressions
    # ------------------------------------------------------------------

    def _build_useful_expression_drafts(
        self,
        learning_data: ContentLearningData,
        language_code: str,
    ) -> list[LearningPostDraft]:
        items = self._safe_list(learning_data.useful_expressions)

        drafts: list[LearningPostDraft] = []

        for index, item in enumerate(items[: self.MAX_USEFUL_EXPRESSION_POSTS]):
            normalized = self._normalize_useful_expression_item(item)

            if not normalized:
                continue

            expression = normalized["expression"]
            meaning = normalized["meaning"]
            examples = normalized["examples"]

            source_key = self._source_key(
                source_type="useful_expression",
                index=index,
                value=expression,
            )

            drafts.append(
                LearningPostDraft(
                    post_type=ContentLearningPost.PostType.DAILY_EXPRESSION,
                    language_code=language_code,
                    title=f'Daily English Expression: "{expression}"',
                    body=self._format_daily_expression_body(
                        expression=expression,
                        meaning=meaning,
                        examples=examples,
                    ),
                    source_key=source_key,
                    extra={
                        "format_version": self.FORMAT_VERSION,
                        "source_type": "useful_expression",
                        "source_index": index,
                        "source_value": expression,
                        "raw_item": item,
                    },
                )
            )

        return drafts

    def _normalize_useful_expression_item(
        self,
        item: Any,
    ) -> dict[str, Any] | None:
        if not isinstance(item, dict):
            return None

        expression = self._first_non_empty(
            item.get("expression"),
            item.get("phrase"),
            item.get("title"),
        )

        meaning = self._first_non_empty(
            item.get("meaning"),
            item.get("definition"),
            item.get("explanation"),
        )

        examples = self._extract_example_sentences(item)

        if not expression or not meaning:
            return None

        return {
            "expression": expression,
            "meaning": meaning,
            "examples": examples,
        }

    def _format_daily_expression_body(
        self,
        expression: str,
        meaning: str,
        examples: list[str],
    ) -> str:
        example_lines = self._format_numbered_example_lines(examples)

        return f"""📌 Daily English Expression

Expression:
"{expression}"

Meaning:
{meaning}

Examples:
{example_lines}

Mini practice:
Write one sentence with "{expression}"

#learnenglish #dailyenglish #englishconversation""".strip()

    # ------------------------------------------------------------------
    # Vocabulary
    # ------------------------------------------------------------------

    def _build_vocabulary_drafts(
        self,
        learning_data: ContentLearningData,
        language_code: str,
    ) -> list[LearningPostDraft]:
        items = self._safe_list(learning_data.vocabulary)

        drafts: list[LearningPostDraft] = []

        for index, item in enumerate(items[: self.MAX_VOCABULARY_POSTS]):
            normalized = self._normalize_vocabulary_item(item)

            if not normalized:
                continue

            word = normalized["word"]
            part_of_speech = normalized["part_of_speech"]
            meaning = normalized["meaning"]
            examples = normalized["examples"]

            source_key = self._source_key(
                source_type="vocabulary",
                index=index,
                value=word,
            )

            drafts.append(
                LearningPostDraft(
                    post_type=ContentLearningPost.PostType.VOCABULARY,
                    language_code=language_code,
                    title=f"English Vocabulary: {word}",
                    body=self._format_vocabulary_body(
                        word=word,
                        part_of_speech=part_of_speech,
                        meaning=meaning,
                        examples=examples,
                    ),
                    source_key=source_key,
                    extra={
                        "format_version": self.FORMAT_VERSION,
                        "source_type": "vocabulary",
                        "source_index": index,
                        "source_value": word,
                        "part_of_speech": part_of_speech,
                        "raw_item": item,
                    },
                )
            )

        return drafts

    def _normalize_vocabulary_item(
        self,
        item: Any,
    ) -> dict[str, Any] | None:
        if not isinstance(item, dict):
            return None

        word = self._first_non_empty(
            item.get("word"),
            item.get("phrase"),
            item.get("term"),
            item.get("expression"),
        )

        part_of_speech = self._first_non_empty(
            item.get("part_of_speech"),
            item.get("pos"),
            item.get("type"),
        )

        meaning = self._first_non_empty(
            item.get("meaning"),
            item.get("definition"),
            item.get("explanation"),
        )

        examples = self._extract_example_sentences(item)

        if not word or not meaning:
            return None

        return {
            "word": word,
            "part_of_speech": part_of_speech,
            "meaning": meaning,
            "examples": examples,
        }

    def _format_vocabulary_body(
        self,
        word: str,
        part_of_speech: str,
        meaning: str,
        examples: list[str],
    ) -> str:
        example_lines = self._format_numbered_example_lines(examples)

        part_of_speech_section = ""

        if part_of_speech:
            part_of_speech_section = f"""
Part of speech:
{part_of_speech}
""".rstrip()

        if part_of_speech_section:
            return f"""🔤 English Vocabulary

Word / Phrase:
{word}

{part_of_speech_section}

Meaning:
{meaning}

Examples:
{example_lines}

Mini practice:
Try to use "{word}" in your own sentence.

#learnenglish #englishvocabulary #englishpractice""".strip()

        return f"""🔤 English Vocabulary

Word / Phrase:
{word}

Meaning:
{meaning}

Examples:
{example_lines}

Mini practice:
Try to use "{word}" in your own sentence.

#learnenglish #englishvocabulary #englishpractice""".strip()

    # ------------------------------------------------------------------
    # Grammar Notes
    # ------------------------------------------------------------------

    def _build_grammar_drafts(
        self,
        learning_data: ContentLearningData,
        language_code: str,
    ) -> list[LearningPostDraft]:
        items = self._safe_list(learning_data.grammar_notes)

        drafts: list[LearningPostDraft] = []

        for index, item in enumerate(items[: self.MAX_GRAMMAR_POSTS]):
            normalized = self._normalize_grammar_item(item)

            if not normalized:
                continue

            pattern = normalized["pattern"]
            explanation = normalized["explanation"]
            examples = normalized["examples"]

            source_key = self._source_key(
                source_type="grammar",
                index=index,
                value=pattern,
            )

            drafts.append(
                LearningPostDraft(
                    post_type=ContentLearningPost.PostType.GRAMMAR_NOTE,
                    language_code=language_code,
                    title=f"English Grammar Tip: {pattern}",
                    body=self._format_grammar_body(
                        pattern=pattern,
                        explanation=explanation,
                        examples=examples,
                    ),
                    source_key=source_key,
                    extra={
                        "format_version": self.FORMAT_VERSION,
                        "source_type": "grammar",
                        "source_index": index,
                        "source_value": pattern,
                        "raw_item": item,
                    },
                )
            )

        return drafts

    def _normalize_grammar_item(
        self,
        item: Any,
    ) -> dict[str, Any] | None:
        if not isinstance(item, dict):
            return None

        pattern = self._first_non_empty(
            item.get("title"),
            item.get("pattern"),
            item.get("rule"),
            item.get("grammar"),
        )

        explanation = self._first_non_empty(
            item.get("explanation"),
            item.get("meaning"),
            item.get("description"),
            item.get("note"),
        )

        examples = self._extract_example_sentences(item)

        if not pattern or not explanation:
            return None

        return {
            "pattern": pattern,
            "explanation": explanation,
            "examples": examples,
        }

    def _format_grammar_body(
        self,
        pattern: str,
        explanation: str,
        examples: list[str],
    ) -> str:
        example_lines = self._format_numbered_example_lines(examples)

        return f"""📘 English Grammar Tip

Pattern:
{pattern}

Explanation:
{explanation}

Examples:
{example_lines}

Mini practice:
Write one sentence using this pattern.

#learnenglish #englishgrammar #englishpractice""".strip()

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _persist_draft(
        self,
        content: Content,
        draft: LearningPostDraft,
        regenerate: bool,
    ) -> ContentLearningPost | None:
        existing_post = (
            ContentLearningPost.objects.filter(
                content=content,
                language_code=draft.language_code,
                source_key=draft.source_key,
            )
            .first()
        )

        if existing_post and not regenerate:
            return existing_post

        if existing_post:
            existing_post.post_type = draft.post_type
            existing_post.title = draft.title
            existing_post.body = draft.body
            existing_post.status = self.DEFAULT_STATUS
            existing_post.extra = draft.extra
            existing_post.save(
                update_fields=[
                    "post_type",
                    "title",
                    "body",
                    "status",
                    "extra",
                    "updated_at",
                ]
            )
            return existing_post

        return ContentLearningPost.objects.create(
            content=content,
            post_type=draft.post_type,
            language_code=draft.language_code,
            title=draft.title,
            body=draft.body,
            source_key=draft.source_key,
            status=self.DEFAULT_STATUS,
            extra=draft.extra,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _safe_list(value: Any) -> list[Any]:
        if isinstance(value, list):
            return value

        return []

    @staticmethod
    def _normalize_language_code(language_code: str) -> str:
        language_code = str(language_code or "en").strip().lower()

        if not language_code:
            return "en"

        return language_code[:10]

    @staticmethod
    def _first_non_empty(*values: Any) -> str:
        for value in values:
            if isinstance(value, str) and value.strip():
                return value.strip()

        return ""

    def _extract_example_sentences(self, item: dict[str, Any]) -> list[str]:
        """
        Example normalize eder.

        vocabulary / useful_expressions:
            {"example": "The worker takes a task from the queue."}

        grammar_notes:
            {"examples": [
                "The API should respond quickly.",
                "A worker should not retry forever."
            ]}
        """

        example_sentences: list[str] = []

        single_example = item.get("example")

        if isinstance(single_example, str) and single_example.strip():
            example_sentences.append(single_example.strip())

        multiple_examples = item.get("examples")

        if isinstance(multiple_examples, list):
            for example_item in multiple_examples:
                if isinstance(example_item, str) and example_item.strip():
                    example_sentences.append(example_item.strip())
                    continue

                if isinstance(example_item, dict):
                    text = self._first_non_empty(
                        example_item.get("text"),
                        example_item.get("sentence"),
                        example_item.get("example"),
                        example_item.get("body"),
                        example_item.get("value"),
                    )

                    if text:
                        example_sentences.append(text)

        return self._dedupe_keep_order(example_sentences)[:3]

    @staticmethod
    def _dedupe_keep_order(items: list[str]) -> list[str]:
        seen = set()
        output = []

        for item in items:
            normalized = item.strip()

            if not normalized:
                continue

            key = normalized.lower()

            if key in seen:
                continue

            seen.add(key)
            output.append(normalized)

        return output

    @staticmethod
    def _format_numbered_example_lines(example_sentences: list[str]) -> str:
        if not example_sentences:
            return "1. Create your own example sentence."

        return "\n".join(
            f"{index + 1}. {sentence}"
            for index, sentence in enumerate(example_sentences[:3])
        )

    @staticmethod
    def _source_key(
        source_type: str,
        index: int,
        value: str,
    ) -> str:
        clean_value = (
            str(value or "")
            .strip()
            .lower()
            .replace(" ", "-")
            .replace("/", "-")
            .replace("\\", "-")
        )

        clean_value = "".join(
            char
            for char in clean_value
            if char.isalnum() or char in {"-", "_"}
        )

        clean_value = clean_value[:80] or "unknown"

        return f"{source_type}:{index}:{clean_value}"