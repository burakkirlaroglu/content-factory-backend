import pytest
from unittest.mock import patch

from django.urls import reverse
from rest_framework.test import APIClient

from apps.content.tests.factories import create_content
from apps.learning.models import ContentLearningData, ContentLearningPost


@pytest.fixture
def api_client():
    return APIClient()


def create_learning_post(content, **kwargs):
    defaults = {
        "post_type": "daily_expression",
        "language_code": "en",
        "title": "Daily English Expression",
        "body": "I’m looking forward to the weekend.",
        "source_key": "daily_expression_look_forward_to",
        "status": ContentLearningPost.Status.DRAFT,
        "extra": {},
    }
    defaults.update(kwargs)
    return ContentLearningPost.objects.create(content=content, **defaults)


@pytest.mark.django_db
def test_learning_data_creates_from_content(api_client):
    content = create_content(
        vocabulary=[{"word": "hello"}],
        grammar_notes=[{"title": "Greeting"}],
        useful_expressions=[{"expression": "How are you?"}],
    )

    response = api_client.get(
        reverse("content-learning-data", kwargs={"content_id": content.id})
    )

    assert response.status_code == 200
    assert response.data["content"] == content.id
    assert response.data["vocabulary"] == [{"word": "hello"}]
    assert response.data["grammar_notes"] == [{"title": "Greeting"}]
    assert response.data["useful_expressions"] == [{"expression": "How are you?"}]

    assert ContentLearningData.objects.filter(content=content).exists()


@pytest.mark.django_db
def test_learning_data_reuses_existing_record(api_client):
    content = create_content()

    ContentLearningData.objects.create(
        content=content,
        vocabulary=[{"word": "existing"}],
        grammar_notes=[],
        useful_expressions=[],
    )

    response = api_client.get(
        reverse("content-learning-data", kwargs={"content_id": content.id})
    )

    assert response.status_code == 200
    assert response.data["vocabulary"] == [{"word": "existing"}]
    assert ContentLearningData.objects.filter(content=content).count() == 1


@pytest.mark.django_db
def test_learning_posts_generate_uses_generator(api_client):
    content = create_content()

    generated_post = create_learning_post(
        content=content,
        title="Generated Post",
        language_code="en",
    )

    with patch(
        "apps.learning.views.LearningPostGenerator.generate_for_content",
        return_value=[generated_post],
    ) as mock_generate:
        response = api_client.post(
            reverse("content-learning-posts-generate", kwargs={"content_id": content.id}),
            {
                "language_code": "en",
                "regenerate": False,
            },
            format="json",
        )

    assert response.status_code == 201
    assert response.data["content_id"] == content.id
    assert response.data["count"] == 1
    assert response.data["posts"][0]["id"] == generated_post.id
    assert response.data["posts"][0]["title"] == "Generated Post"

    mock_generate.assert_called_once()
    _, kwargs = mock_generate.call_args
    assert kwargs["content"] == content
    assert kwargs["language_code"] == "en"
    assert kwargs["regenerate"] is False


@pytest.mark.django_db
def test_learning_posts_generate_uses_serializer_defaults(api_client):
    content = create_content()

    generated_post = create_learning_post(content=content)

    with patch(
        "apps.learning.views.LearningPostGenerator.generate_for_content",
        return_value=[generated_post],
    ) as mock_generate:
        response = api_client.post(
            reverse("content-learning-posts-generate", kwargs={"content_id": content.id}),
            {},
            format="json",
        )

    assert response.status_code == 201

    _, kwargs = mock_generate.call_args
    assert kwargs["language_code"] == "en"
    assert kwargs["regenerate"] is False


@pytest.mark.django_db
def test_learning_posts_list_excludes_archived_posts(api_client):
    content = create_content()

    visible_post = create_learning_post(
        content=content,
        title="Visible Post",
        status=ContentLearningPost.Status.DRAFT,
    )

    create_learning_post(
        content=content,
        title="Archived Post",
        status=ContentLearningPost.Status.ARCHIVED,
    )

    response = api_client.get(
        reverse("content-learning-posts", kwargs={"content_id": content.id})
    )

    assert response.status_code == 200
    assert response.data["content_id"] == content.id
    assert response.data["count"] == 1
    assert response.data["posts"][0]["id"] == visible_post.id
    assert response.data["posts"][0]["title"] == "Visible Post"


@pytest.mark.django_db
def test_learning_post_detail_returns_post(api_client):
    content = create_content()
    post = create_learning_post(content=content, title="Detail Post")

    response = api_client.get(
        reverse(
            "content-learning-post-detail",
            kwargs={
                "content_id": content.id,
                "learning_post_id": post.id,
            },
        )
    )

    assert response.status_code == 200
    assert response.data["id"] == post.id
    assert response.data["title"] == "Detail Post"


@pytest.mark.django_db
def test_learning_post_patch_updates_status(api_client):
    content = create_content()
    post = create_learning_post(
        content=content,
        status=ContentLearningPost.Status.DRAFT,
    )

    response = api_client.patch(
        reverse(
            "content-learning-post-detail",
            kwargs={
                "content_id": content.id,
                "learning_post_id": post.id,
            },
        ),
        {
            "status": ContentLearningPost.Status.PUBLISHED,
        },
        format="json",
    )

    assert response.status_code == 200
    assert response.data["status"] == ContentLearningPost.Status.PUBLISHED

    post.refresh_from_db()
    assert post.status == ContentLearningPost.Status.PUBLISHED


@pytest.mark.django_db
def test_learning_post_patch_rejects_invalid_status(api_client):
    content = create_content()
    post = create_learning_post(content=content)

    response = api_client.patch(
        reverse(
            "content-learning-post-detail",
            kwargs={
                "content_id": content.id,
                "learning_post_id": post.id,
            },
        ),
        {
            "status": "invalid_status",
        },
        format="json",
    )

    assert response.status_code == 400
    assert "status" in response.data