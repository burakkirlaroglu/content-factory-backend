import pytest

from apps.content.tests.factories import create_content
from apps.learning.services.learning_data_service import LearningDataService
from apps.scripts.services.manual_conversation_service import ManualConversationService
from apps.scripts.services.script_data_service import ScriptDataService
from apps.scripts.tests.fixtures import build_valid_manual_conversation_payload


@pytest.mark.django_db
def test_manual_conversation_payload_can_be_applied_to_content():
    content = create_content()
    payload = build_valid_manual_conversation_payload()

    ManualConversationService.apply_to_content(
        content=content,
        payload=payload,
    )

    content.refresh_from_db()

    script_payload = ScriptDataService.get_payload_for_content(content)
    learning_payload = LearningDataService.get_payload_for_content(content)

    assert script_payload["manual_conversation_payload"] == payload
    assert script_payload["scene"] == payload["scene"]
    assert script_payload["dialogue"] == payload["dialogue"]

    assert learning_payload["vocabulary"] == payload["vocabulary"]
    assert learning_payload["grammar_notes"] == payload["grammar_notes"]
    assert learning_payload["useful_expressions"] == payload["useful_expressions"]