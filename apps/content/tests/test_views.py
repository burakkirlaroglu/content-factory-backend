import pytest
from unittest.mock import Mock, patch

from django.urls import reverse

from apps.content.models import Content
from apps.content.tests.factories import create_content
from apps.media.services.media_asset_service import MediaAssetService
from apps.pipelines.models import ContentPipelineEvent
from apps.publishing.services.publication_service import YouTubePublicationService
from apps.scripts.services.script_data_service import ScriptDataService
from apps.scripts.tests.fixtures import build_valid_manual_conversation_payload


def make_mock_task(task_id="test-task-id"):
    task = Mock()
    task.id = task_id
    return task


@pytest.mark.django_db
def test_content_list_returns_contents(viewer_client):
    create_content(title="First Content")
    create_content(title="Second Content")

    response = viewer_client.get(reverse("content-list"))

    assert response.status_code == 200
    assert len(response.data) == 2


@pytest.mark.django_db
def test_content_detail_returns_content(viewer_client):
    content = create_content(title="Detail Test")

    response = viewer_client.get(
        reverse("content-detail", kwargs={"content_id": content.id})
    )

    assert response.status_code == 200
    assert response.data["id"] == content.id
    assert response.data["title"] == "Detail Test"


@pytest.mark.django_db
def test_content_status_returns_content_status(viewer_client):
    content = create_content(status="pending")

    response = viewer_client.get(
        reverse("content-status", kwargs={"content_id": content.id})
    )

    assert response.status_code == 200
    assert response.data["status"] == "pending"


@pytest.mark.django_db
def test_content_create_manual_conversation_sets_waiting_status(editor_client):
    payload = {
        "title": "Manual Content",
        "topic": "Daily English",
        "language": "english",
        "pipeline_type": "manual_conversation",
        "start_pipeline": False,
    }

    response = editor_client.post(
        reverse("content-create"),
        payload,
        format="json",
    )

    assert response.status_code == 201, response.data

    content = Content.objects.get(id=response.data["content"]["id"])

    assert content.pipeline_type == "manual_conversation"
    assert content.status == "waiting_manual_conversation"
    assert response.data["task_id"] is None

    assert ContentPipelineEvent.objects.filter(
        content=content,
        status="waiting_manual_conversation",
    ).exists()


@pytest.mark.django_db
def test_content_create_full_auto_starts_pipeline(editor_client):
    mocked_task = make_mock_task()

    payload = {
        "title": "Full Auto Content",
        "topic": "Daily English",
        "language": "english",
        "pipeline_type": "full_auto",
        "start_pipeline": True,
    }

    with patch(
        "apps.content.services.content_creation_service.run_content_pipeline",
        return_value=mocked_task,
    ) as mock_run_pipeline:
        response = editor_client.post(
            reverse("content-create"),
            payload,
            format="json",
        )

    assert response.status_code == 201, response.data

    content = Content.objects.get(id=response.data["content"]["id"])

    assert response.data["task_id"] == "test-task-id"
    mock_run_pipeline.assert_called_once_with(content.id)


@pytest.mark.django_db
def test_content_generate_script_rejects_manual_conversation_content(editor_client):
    content = create_content(pipeline_type="manual_conversation")

    response = editor_client.post(
        reverse("content-generate-script", kwargs={"content_id": content.id}),
        {},
        format="json",
    )

    assert response.status_code == 400
    assert "manual_conversation pipeline" in response.data["detail"]


@pytest.mark.django_db
def test_content_generate_script_runs_dialogue_service(editor_client):
    content = create_content(pipeline_type="full_auto")

    mocked_result = {
        "scene": "Podcast studio",
        "dialogue": [{"speaker": "Olivia", "text": "Hello"}],
        "vocabulary": [{"word": "hello"}],
        "grammar_notes": [{"title": "Greeting"}],
        "useful_expressions": [{"expression": "How are you?"}],
    }

    with patch(
        "apps.content.views.DialogueService.generate",
        return_value=mocked_result,
    ) as mock_generate:
        response = editor_client.post(
            reverse("content-generate-script", kwargs={"content_id": content.id}),
            {},
            format="json",
        )

    assert response.status_code == 200
    assert response.data["result"]["scene"] == "Podcast studio"
    assert response.data["result"]["dialogue_item_count"] == 1
    assert response.data["result"]["vocabulary_count"] == 1

    mock_generate.assert_called_once_with(content)


@pytest.mark.django_db
def test_content_start_pipeline_rejects_manual_conversation_content(editor_client):
    content = create_content(pipeline_type="manual_conversation")

    response = editor_client.post(
        reverse("content-start-pipeline", kwargs={"content_id": content.id}),
        {},
        format="json",
    )

    assert response.status_code == 400
    assert "Use /manual-conversation/start-pipeline/ endpoint" in response.data["detail"]


@pytest.mark.django_db
def test_content_start_pipeline_runs_task(editor_client):
    content = create_content(pipeline_type="full_auto")
    mocked_task = make_mock_task()

    with patch(
        "apps.content.views.run_content_pipeline",
        return_value=mocked_task,
    ) as mock_run_pipeline:
        response = editor_client.post(
            reverse("content-start-pipeline", kwargs={"content_id": content.id}),
            {},
            format="json",
        )

    assert response.status_code == 202
    assert response.data["content_id"] == content.id
    assert response.data["task_id"] == "test-task-id"

    mock_run_pipeline.assert_called_once_with(content.id)


@pytest.mark.django_db
def test_manual_conversation_submit_rejects_non_manual_content(editor_client):
    content = create_content(pipeline_type="full_auto")
    payload = build_valid_manual_conversation_payload()

    response = editor_client.post(
        reverse("manual-conversation-submit", kwargs={"content_id": content.id}),
        payload,
        format="json",
    )

    assert response.status_code == 400
    assert response.data["detail"] == (
        "This content is not configured for manual_conversation pipeline."
    )


@pytest.mark.django_db
def test_manual_conversation_submit_queues_task(editor_client):
    content = create_content(pipeline_type="manual_conversation")
    payload = build_valid_manual_conversation_payload()
    mocked_task = make_mock_task()

    with patch(
        "apps.content.views.apply_manual_conversation.delay",
        return_value=mocked_task,
    ) as mock_delay:
        response = editor_client.post(
            reverse("manual-conversation-submit", kwargs={"content_id": content.id}),
            payload,
            format="json",
        )

    assert response.status_code == 202
    assert response.data["content_id"] == content.id
    assert response.data["task_id"] == "test-task-id"
    assert response.data["message"] == "Manual conversation submitted for validation."

    mock_delay.assert_called_once_with(content.id, payload)


@pytest.mark.django_db
def test_manual_conversation_start_pipeline_rejects_non_manual_content(editor_client):
    content = create_content(pipeline_type="full_auto")

    response = editor_client.post(
        reverse("manual-conversation-start-pipeline", kwargs={"content_id": content.id}),
        {},
        format="json",
    )

    assert response.status_code == 400
    assert response.data["detail"] == (
        "This content is not configured for manual_conversation pipeline."
    )


@pytest.mark.django_db
def test_manual_conversation_start_pipeline_requires_dialogue(editor_client):
    content = create_content(
        pipeline_type="manual_conversation",
    )

    ScriptDataService.update_for_content(
        content=content,
        scene="Podcast studio",
        dialogue=[],
    )

    response = editor_client.post(
        reverse("manual-conversation-start-pipeline", kwargs={"content_id": content.id}),
        {},
        format="json",
    )

    assert response.status_code == 400
    assert response.data["detail"] == (
        "Manual conversation is missing. "
        "Submit manual conversation before starting pipeline."
    )


@pytest.mark.django_db
def test_manual_conversation_start_pipeline_requires_scene(editor_client):
    payload = build_valid_manual_conversation_payload()

    content = create_content(
        pipeline_type="manual_conversation",
    )

    ScriptDataService.update_for_content(
        content=content,
        scene="",
        dialogue=payload["dialogue"],
    )

    response = editor_client.post(
        reverse("manual-conversation-start-pipeline", kwargs={"content_id": content.id}),
        {},
        format="json",
    )

    assert response.status_code == 400
    assert response.data["detail"] == (
        "Scene is missing. Submit manual conversation before starting pipeline."
    )


@pytest.mark.django_db
def test_manual_conversation_start_pipeline_runs_task(editor_client):
    payload = build_valid_manual_conversation_payload()

    content = create_content(
        pipeline_type="manual_conversation",
    )

    ScriptDataService.update_for_content(
        content=content,
        scene=payload["scene"],
        dialogue=payload["dialogue"],
    )

    mocked_task = make_mock_task()

    with patch(
        "apps.content.views.run_manual_conversation_pipeline",
        return_value=mocked_task,
    ) as mock_run_pipeline:
        response = editor_client.post(
            reverse("manual-conversation-start-pipeline", kwargs={"content_id": content.id}),
            {},
            format="json",
        )

    assert response.status_code == 202
    assert response.data["content_id"] == content.id
    assert response.data["task_id"] == "test-task-id"
    assert response.data["message"] == "Manual conversation media pipeline started."

    mock_run_pipeline.assert_called_once_with(content.id)


@pytest.mark.django_db
def test_youtube_upload_requires_done_content(admin_client):
    content = create_content(status="pending")

    MediaAssetService.update_for_content(
        content=content,
        video_path="videos/test.mp4",
    )

    response = admin_client.post(
        reverse("content-youtube-upload", kwargs={"content_id": content.id}),
        {},
        format="json",
    )

    assert response.status_code == 400
    assert response.data["detail"] == "Content must be done before YouTube upload can start."


@pytest.mark.django_db
def test_youtube_upload_requires_video_path(admin_client):
    content = create_content(status="done")

    response = admin_client.post(
        reverse("content-youtube-upload", kwargs={"content_id": content.id}),
        {},
        format="json",
    )

    assert response.status_code == 400
    assert response.data["detail"] == "Content has no generated video_path."


@pytest.mark.django_db
def test_youtube_upload_rejects_already_uploaded_content(admin_client):
    content = create_content(status="done")

    MediaAssetService.update_for_content(
        content=content,
        video_path="videos/test.mp4",
    )

    publication = YouTubePublicationService.update_metadata_for_content(
        content=content,
        title="Test YouTube Title",
        description="Test YouTube Description",
        tags=["test"],
    )

    publication.video_id = "youtube-123"
    publication.url = "https://youtube.com/watch?v=youtube-123"
    publication.status = "uploaded"
    publication.save(
        update_fields=[
            "video_id",
            "url",
            "status",
            "updated_at",
        ]
    )

    response = admin_client.post(
        reverse("content-youtube-upload", kwargs={"content_id": content.id}),
        {},
        format="json",
    )

    assert response.status_code == 409
    assert response.data["detail"] == "Content has already been uploaded to YouTube."
    assert response.data["youtube_video_id"] == "youtube-123"


@pytest.mark.django_db
def test_youtube_upload_queues_task(admin_client):
    content = create_content(status="done")

    MediaAssetService.update_for_content(
        content=content,
        video_path="videos/test.mp4",
    )

    YouTubePublicationService.update_metadata_for_content(
        content=content,
        title="Test YouTube Title",
        description="Test YouTube Description",
        tags=["test"],
    )

    mocked_task = make_mock_task()

    with patch(
        "apps.content.views.upload_to_youtube.delay",
        return_value=mocked_task,
    ) as mock_delay:
        response = admin_client.post(
            reverse("content-youtube-upload", kwargs={"content_id": content.id}),
            {},
            format="json",
        )

    assert response.status_code == 202
    assert response.data["content_id"] == content.id
    assert response.data["task_id"] == "test-task-id"
    assert response.data["message"] == "YouTube upload task queued."

    mock_delay.assert_called_once_with(content.id)

    assert ContentPipelineEvent.objects.filter(
        content=content,
        status="youtube_upload_queued",
    ).exists()