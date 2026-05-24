import pytest

from apps.content.models import Content


@pytest.mark.django_db
def test_content_can_be_created():
    content = Content.objects.create(
        title="Test Content",
    )

    assert content.id is not None
    assert content.title == "Test Content"