import pytest

from apps.content.tests.factories import create_content
from apps.scripts.services.manual_conversation_service import ManualConversationService
from apps.scripts.tests.fixtures import build_valid_manual_conversation_payload


@pytest.mark.django_db
def test_manual_conversation_payload_can_be_applied_to_content():
    content = create_content()
    payload = build_valid_manual_conversation_payload()

    ManualConversationService.apply_to_content(content=content, payload=payload)

    content.refresh_from_db()

    assert content.manual_conversation_payload == payload
    assert content.scene == payload["scene"]
    assert content.dialogue == payload["dialogue"]
    assert content.vocabulary == payload["vocabulary"]
    assert content.grammar_notes == payload["grammar_notes"]
    assert content.useful_expressions == payload["useful_expressions"]