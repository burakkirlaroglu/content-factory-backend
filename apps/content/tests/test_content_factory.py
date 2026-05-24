import pytest

from apps.content.tests.factories import create_content


@pytest.mark.django_db
def test_create_content_factory_works():
    content = create_content()

    assert content.id is not None
    assert content.title == "Test Content"
    assert content.topic == "Daily English Conversation"
    assert content.language == "en"
    assert content.status == "pending"