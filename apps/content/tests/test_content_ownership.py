# apps/content/tests/test_content_ownership.py

import pytest
from django.urls import reverse

from apps.content.tests.factories import create_content
from apps.content.serializers import ContentDetailSerializer, ContentListSerializer


@pytest.mark.django_db
def test_content_create_assigns_request_user(admin_client, admin_user, editor_client, editor_user):
    response = admin_client.post(
        reverse("content-create"),
        data={
            "title": "Owned Content",
            "topic": "Ordering Coffee",
            "language": "english",
            "level": "A2",
            "duration_minutes": 5,
            "pipeline_type": "manual_conversation",
            "start_pipeline": False,
        },
        format="json",
    )

    assert response.status_code == 201

    data = response.json()
    content = data["content"]

    assert content["created_by"]["id"] == admin_user.id
    assert content["created_by"]["username"] == admin_user.username


@pytest.mark.django_db
def test_content_serializers_include_created_by(editor_user):
    content = create_content(created_by=editor_user)

    detail_data = ContentDetailSerializer(content).data
    list_data = ContentListSerializer(content).data

    assert detail_data["created_by"]["id"] == editor_user.id
    assert detail_data["created_by"]["username"] == editor_user.username

    assert list_data["created_by"]["id"] == editor_user.id
    assert list_data["created_by"]["username"] == editor_user.username