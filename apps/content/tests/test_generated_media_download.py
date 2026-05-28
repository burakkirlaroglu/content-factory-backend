# apps/content/tests/test_generated_media_download.py

import pytest
from django.test import override_settings
from django.urls import reverse

from apps.content.tests.factories import create_content
from apps.media.services.media_asset_service import MediaAssetService


def write_storage_file(tmp_path, key: str, content: bytes = b"fake-video"):
    file_path = tmp_path / key
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_bytes(content)
    return file_path


@pytest.mark.django_db
def test_owner_can_download_generated_video(
    editor_client,
    editor_user,
    tmp_path,
):
    storage_key = "contents/1/videos/video.mp4"
    write_storage_file(tmp_path, storage_key, b"fake-video")

    content = create_content(created_by=editor_user)

    MediaAssetService.update_for_content(
        content=content,
        video_path=storage_key,
    )

    with override_settings(
        STORAGE_BACKEND="local",
        LOCAL_STORAGE_ROOT=tmp_path,
        MEDIA_WORKDIR=str(tmp_path / "workdir"),
    ):
        response = editor_client.get(
            reverse(
                "content-generated-media-download",
                kwargs={
                    "content_id": content.id,
                    "asset_type": "video",
                },
            )
        )

    assert response.status_code == 200
    assert response["Content-Type"] == "video/mp4"
    assert "attachment" in response["Content-Disposition"]


@pytest.mark.django_db
def test_admin_can_download_other_users_generated_video(
    admin_client,
    editor_user,
    tmp_path,
):
    storage_key = "contents/1/videos/video.mp4"
    write_storage_file(tmp_path, storage_key, b"fake-video")

    content = create_content(created_by=editor_user)

    MediaAssetService.update_for_content(
        content=content,
        video_path=storage_key,
    )

    with override_settings(
        STORAGE_BACKEND="local",
        LOCAL_STORAGE_ROOT=tmp_path,
        MEDIA_WORKDIR=str(tmp_path / "workdir"),
    ):
        response = admin_client.get(
            reverse(
                "content-generated-media-download",
                kwargs={
                    "content_id": content.id,
                    "asset_type": "video",
                },
            )
        )

    assert response.status_code == 200


@pytest.mark.django_db
def test_non_owner_cannot_download_generated_video(
    viewer_client,
    editor_user,
    tmp_path,
):
    storage_key = "contents/1/videos/video.mp4"
    write_storage_file(tmp_path, storage_key, b"fake-video")

    content = create_content(created_by=editor_user)

    MediaAssetService.update_for_content(
        content=content,
        video_path=storage_key,
    )

    with override_settings(
        STORAGE_BACKEND="local",
        LOCAL_STORAGE_ROOT=tmp_path,
        MEDIA_WORKDIR=str(tmp_path / "workdir"),
    ):
        response = viewer_client.get(
            reverse(
                "content-generated-media-download",
                kwargs={
                    "content_id": content.id,
                    "asset_type": "video",
                },
            )
        )

    assert response.status_code == 403


@pytest.mark.django_db
def test_download_returns_404_when_asset_path_is_missing(
    editor_client,
    editor_user,
):
    content = create_content(created_by=editor_user)

    response = editor_client.get(
        reverse(
            "content-generated-media-download",
            kwargs={
                "content_id": content.id,
                "asset_type": "video",
            },
        )
    )

    assert response.status_code == 404


@pytest.mark.django_db
def test_download_returns_404_when_file_does_not_exist(
    editor_client,
    editor_user,
    tmp_path,
):
    content = create_content(created_by=editor_user)

    MediaAssetService.update_for_content(
        content=content,
        video_path="contents/1/videos/missing-video.mp4",
    )

    with override_settings(
        STORAGE_BACKEND="local",
        LOCAL_STORAGE_ROOT=tmp_path,
        MEDIA_WORKDIR=str(tmp_path / "workdir"),
    ):
        response = editor_client.get(
            reverse(
                "content-generated-media-download",
                kwargs={
                    "content_id": content.id,
                    "asset_type": "video",
                },
            )
        )

    assert response.status_code == 404


@pytest.mark.django_db
def test_download_rejects_unknown_asset_type(
    editor_client,
    editor_user,
):
    content = create_content(created_by=editor_user)

    response = editor_client.get(
        reverse(
            "content-generated-media-download",
            kwargs={
                "content_id": content.id,
                "asset_type": "banana",
            },
        )
    )

    assert response.status_code == 400