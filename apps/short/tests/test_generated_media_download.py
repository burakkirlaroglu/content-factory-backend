import pytest
from django.test import override_settings
from django.urls import reverse

from apps.content.tests.factories import create_content
from apps.short.models import ContentShort


def create_short_for_content(
    *,
    content,
    audio_path="",
    video_path="",
):
    return ContentShort.objects.create(
        content=content,
        short_type=ContentShort.ShortType.DAILY_EXPRESSION,
        language_code="en",
        title="Test Short",
        script="Test script",
        segments=[],
        duration_seconds=20,
        source_type="",
        source_index=None,
        source_payload={},
        audio_path=audio_path,
        video_path=video_path,
        status=ContentShort.Status.DONE,
    )


@pytest.mark.django_db
def test_owner_can_download_generated_short_video(
    editor_client,
    editor_user,
    tmp_path,
):
    file_path = tmp_path / "outputs" / "shorts" / "short-video.mp4"
    file_path.parent.mkdir(parents=True)
    file_path.write_bytes(b"fake-short-video")

    content = create_content(created_by=editor_user)
    short = create_short_for_content(
        content=content,
        video_path="outputs/shorts/short-video.mp4",
    )

    with override_settings(BASE_DIR=tmp_path):
        response = editor_client.get(
            reverse(
                "short-generated-media-download",
                kwargs={
                    "short_id": short.id,
                    "asset_type": "video",
                },
            )
        )

    assert response.status_code == 200
    assert response["Content-Type"] == "video/mp4"
    assert "attachment" in response["Content-Disposition"]


@pytest.mark.django_db
def test_admin_can_download_other_users_generated_short_video(
    admin_client,
    editor_user,
    tmp_path,
):
    file_path = tmp_path / "outputs" / "shorts" / "short-video.mp4"
    file_path.parent.mkdir(parents=True)
    file_path.write_bytes(b"fake-short-video")

    content = create_content(created_by=editor_user)
    short = create_short_for_content(
        content=content,
        video_path="outputs/shorts/short-video.mp4",
    )

    with override_settings(BASE_DIR=tmp_path):
        response = admin_client.get(
            reverse(
                "short-generated-media-download",
                kwargs={
                    "short_id": short.id,
                    "asset_type": "video",
                },
            )
        )

    assert response.status_code == 200


@pytest.mark.django_db
def test_non_owner_cannot_download_generated_short_video(
    viewer_client,
    editor_user,
    tmp_path,
):
    file_path = tmp_path / "outputs" / "shorts" / "short-video.mp4"
    file_path.parent.mkdir(parents=True)
    file_path.write_bytes(b"fake-short-video")

    content = create_content(created_by=editor_user)
    short = create_short_for_content(
        content=content,
        video_path="outputs/shorts/short-video.mp4",
    )

    with override_settings(BASE_DIR=tmp_path):
        response = viewer_client.get(
            reverse(
                "short-generated-media-download",
                kwargs={
                    "short_id": short.id,
                    "asset_type": "video",
                },
            )
        )

    assert response.status_code == 403


@pytest.mark.django_db
def test_short_download_returns_404_when_asset_path_is_missing(
    editor_client,
    editor_user,
):
    content = create_content(created_by=editor_user)
    short = create_short_for_content(content=content)

    response = editor_client.get(
        reverse(
            "short-generated-media-download",
            kwargs={
                "short_id": short.id,
                "asset_type": "video",
            },
        )
    )

    assert response.status_code == 404


@pytest.mark.django_db
def test_short_download_returns_404_when_file_does_not_exist(
    editor_client,
    editor_user,
    tmp_path,
):
    content = create_content(created_by=editor_user)
    short = create_short_for_content(
        content=content,
        video_path="outputs/shorts/missing.mp4",
    )

    with override_settings(BASE_DIR=tmp_path):
        response = editor_client.get(
            reverse(
                "short-generated-media-download",
                kwargs={
                    "short_id": short.id,
                    "asset_type": "video",
                },
            )
        )

    assert response.status_code == 404


@pytest.mark.django_db
def test_short_download_rejects_unknown_asset_type(
    editor_client,
    editor_user,
):
    content = create_content(created_by=editor_user)
    short = create_short_for_content(content=content)

    response = editor_client.get(
        reverse(
            "short-generated-media-download",
            kwargs={
                "short_id": short.id,
                "asset_type": "banana",
            },
        )
    )

    assert response.status_code == 400