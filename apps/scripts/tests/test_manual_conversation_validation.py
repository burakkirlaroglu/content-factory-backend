import pytest

from apps.scripts.services.manual_conversation_service import (
    ManualConversationService,
    ManualConversationValidationError,
)
from apps.scripts.tests.fixtures import build_valid_manual_conversation_payload


def test_dialogue_requires_emotion_field():
    payload = build_valid_manual_conversation_payload()
    del payload["dialogue"][0]["emotion"]

    with pytest.raises(ManualConversationValidationError):
        ManualConversationService.validate(payload)


def test_valid_dialogue_passes_validation():
    payload = build_valid_manual_conversation_payload()

    ManualConversationService.validate(payload)

def test_scene_must_be_required():
    payload = build_valid_manual_conversation_payload()
    del payload["scene"]

    with pytest.raises(ManualConversationValidationError):
        ManualConversationService.validate(payload)


def test_scene_must_be_non_empty_string():
    payload = build_valid_manual_conversation_payload()
    payload["scene"] = ""

    with pytest.raises(ManualConversationValidationError):
        ManualConversationService.validate(payload)


def test_dialogue_must_be_required():
    payload = build_valid_manual_conversation_payload()
    del payload["dialogue"]

    with pytest.raises(ManualConversationValidationError):
        ManualConversationService.validate(payload)


def test_dialogue_must_not_be_empty():
    payload = build_valid_manual_conversation_payload()
    payload["dialogue"] = []

    with pytest.raises(ManualConversationValidationError):
        ManualConversationService.validate(payload)


def test_dialogue_item_requires_speaker():
    payload = build_valid_manual_conversation_payload()
    del payload["dialogue"][0]["speaker"]

    with pytest.raises(ManualConversationValidationError):
        ManualConversationService.validate(payload)


def test_dialogue_item_requires_text():
    payload = build_valid_manual_conversation_payload()
    del payload["dialogue"][0]["text"]

    with pytest.raises(ManualConversationValidationError):
        ManualConversationService.validate(payload)