import pytest

from apps.content.tests.factories import create_content
from apps.scripts.models import ContentSection
from apps.scripts.services.dialogue_service import DialogueService


class TestDialogueNormalization:

    def test_normalize_dialogue_removes_invalid_speaker(self):
        raw_dialogue = [
            {
                "speaker": "Olivia",
                "text": "Hello there!",
                "emotion": "curious",
                "pause_after_seconds": 0.4,
            },
            {
                "speaker": "UnknownSpeaker",
                "text": "This should be removed.",
                "emotion": "neutral",
                "pause_after_seconds": 0.4,
            },
        ]

        result = DialogueService._normalize_dialogue(raw_dialogue)

        assert len(result) == 1
        assert result[0]["speaker"] == "Olivia"

    def test_normalize_dialogue_removes_empty_text(self):
        raw_dialogue = [
            {
                "speaker": "Olivia",
                "text": "",
                "emotion": "curious",
                "pause_after_seconds": 0.4,
            }
        ]

        result = DialogueService._normalize_dialogue(raw_dialogue)

        assert result == []

    def test_normalize_dialogue_normalizes_invalid_emotion(self):
        raw_dialogue = [
            {
                "speaker": "Olivia",
                "text": "Hello!",
                "emotion": "super_angry",
                "pause_after_seconds": 0.4,
            }
        ]

        result = DialogueService._normalize_dialogue(raw_dialogue)

        assert result[0]["emotion"] == "neutral"

    def test_normalize_dialogue_clamps_pause_value(self):
        raw_dialogue = [
            {
                "speaker": "Olivia",
                "text": "Hello!",
                "emotion": "curious",
                "pause_after_seconds": 99,
            }
        ]

        result = DialogueService._normalize_dialogue(raw_dialogue)

        assert result[0]["pause_after_seconds"] == 0.65

    def test_normalize_dialogue_uses_default_pause_for_invalid_value(self):
        raw_dialogue = [
            {
                "speaker": "Olivia",
                "text": "Hello!",
                "emotion": "curious",
                "pause_after_seconds": "invalid",
            }
        ]

        result = DialogueService._normalize_dialogue(raw_dialogue)

        assert result[0]["pause_after_seconds"] == 0.4


class TestDialogueCleanup:

    def test_remove_duplicate_turns(self):
        existing_dialogue = [
            {"speaker": "Olivia", "text": "Hello there!"}
        ]

        new_dialogue = [
            {"speaker": "William", "text": "Hello there!"},
            {"speaker": "William", "text": "Nice to meet you."},
        ]

        result = DialogueService._remove_duplicate_turns(
            existing_dialogue=existing_dialogue,
            new_dialogue=new_dialogue,
        )

        assert len(result) == 1
        assert result[0]["text"] == "Nice to meet you."

    def test_remove_weak_filler_turns(self):
        dialogue = [
            {
                "speaker": "Olivia",
                "text": "That's great to hear!",
            },
            {
                "speaker": "William",
                "text": "Let's continue with the lesson.",
            },
        ]

        result = DialogueService._remove_weak_filler_turns(
            new_dialogue=dialogue,
            is_final_section=False,
        )

        assert len(result) == 1
        assert result[0]["text"] == "Let's continue with the lesson."

    def test_final_section_keeps_filler_turns(self):
        dialogue = [
            {
                "speaker": "Olivia",
                "text": "That's great to hear!",
            }
        ]

        result = DialogueService._remove_weak_filler_turns(
            new_dialogue=dialogue,
            is_final_section=True,
        )

        assert len(result) == 1


class TestDialogueValidation:

    def test_has_bad_speaker_run_returns_true(self):
        dialogue = [
            {"speaker": "Olivia"},
            {"speaker": "Olivia"},
            {"speaker": "Olivia"},
        ]

        result = DialogueService._has_bad_speaker_run(dialogue)

        assert result is True

    def test_has_bad_speaker_run_returns_false(self):
        dialogue = [
            {"speaker": "Olivia"},
            {"speaker": "William"},
            {"speaker": "Olivia"},
        ]

        result = DialogueService._has_bad_speaker_run(dialogue)

        assert result is False

    @pytest.mark.django_db
    def test_validate_section_dialogue_detects_short_section(self):
        content = create_content()

        section = ContentSection.objects.create(
            content=content,
            index=1,
            name="Introduction",
            target_words=100,
            target_turns=10,
            rules=[],
            dialogue=[],
            review={},
        )

        dialogue = [
            {
                "speaker": "Olivia",
                "text": "Hello!",
                "emotion": "curious",
                "pause_after_seconds": 0.4,
            }
        ]

        result = DialogueService._validate_section_dialogue(
            section=section,
            section_dialogue=dialogue,
            previous_dialogue=[],
        )

        assert result is not None
        assert result["passes"] is False
        assert len(result["problems"]) > 0

    def test_section_needs_rewrite_when_passes_false(self):
        review = {
            "passes": False,
            "score": 10,
        }

        result = DialogueService._section_needs_rewrite(review)

        assert result is True

    def test_section_needs_rewrite_when_score_too_low(self):
        review = {
            "passes": True,
            "score": 5,
        }

        result = DialogueService._section_needs_rewrite(review)

        assert result is True

    def test_section_needs_rewrite_returns_false_for_good_review(self):
        review = {
            "passes": True,
            "score": 9,
        }

        result = DialogueService._section_needs_rewrite(review)

        assert result is False


class TestHelpers:

    def test_safe_int_returns_int(self):
        assert DialogueService._safe_int("5") == 5

    def test_safe_int_returns_fallback(self):
        assert DialogueService._safe_int("invalid", fallback=99) == 99

    def test_ensure_list_returns_same_list(self):
        value = [1, 2, 3]

        result = DialogueService._ensure_list(value)

        assert result == [1, 2, 3]

    def test_ensure_list_wraps_single_value(self):
        result = DialogueService._ensure_list("hello")

        assert result == ["hello"]

    def test_ensure_list_returns_empty_list_for_none(self):
        result = DialogueService._ensure_list(None)

        assert result == []