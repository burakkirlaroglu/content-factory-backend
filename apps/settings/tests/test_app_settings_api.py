# tests/settings/test_app_settings_api.py

import pytest

from apps.settings.registry import AppSettingKeys, TTSMode



@pytest.mark.django_db
def test_app_settings_list_returns_default_tts_mode(admin_client):
    response = admin_client.get("/api/app-settings/")

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data, list)
    assert len(data) >= 1

    tts_setting = next(
        item for item in data
        if item["key"] == AppSettingKeys.TTS_MODE
    )

    assert tts_setting["value"] == TTSMode.REAL
    assert tts_setting["allowed_values"] == [
        TTSMode.REAL,
        TTSMode.SILENT,
    ]


@pytest.mark.django_db
def test_app_settings_patch_updates_tts_mode_to_silent(admin_client):
    response = admin_client.patch(
        f"/api/app-settings/{AppSettingKeys.TTS_MODE}/",
        data={"value": TTSMode.SILENT},
        format="json",
    )

    assert response.status_code == 200

    data = response.json()

    assert data["key"] == AppSettingKeys.TTS_MODE
    assert data["value"] == TTSMode.SILENT
    assert data["allowed_values"] == [
        TTSMode.REAL,
        TTSMode.SILENT,
    ]


@pytest.mark.django_db
def test_app_settings_patch_rejects_invalid_tts_mode(admin_client):
    response = admin_client.patch(
        f"/api/app-settings/{AppSettingKeys.TTS_MODE}/",
        data={"value": "banana"},
        format="json",
    )

    assert response.status_code == 400

    data = response.json()

    assert "detail" in data
    assert "Invalid value" in data["detail"]


@pytest.mark.django_db
def test_app_settings_patch_rejects_unknown_key(admin_client):
    response = admin_client.patch(
        "/api/app-settings/unknown_setting/",
        data={"value": "silent"},
        format="json",
    )

    assert response.status_code == 404

    data = response.json()

    assert "detail" in data
    assert "Unknown setting key" in data["detail"]