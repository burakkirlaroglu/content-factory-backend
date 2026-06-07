from __future__ import annotations

import pytest

from django.contrib.auth import get_user_model

from apps.accounts.models import UserDailyGenerationUsage, UserProfile, UserRole
from apps.content.constants import PipelineStep
from apps.content.models import Content
from apps.pipelines.services.pipeline_generation_quota_service import (
    PipelineGenerationQuotaExceeded,
    PipelineGenerationQuotaService,
)
from apps.pipelines.services.pipeline_state_service import PipelineStateService


pytestmark = pytest.mark.django_db


@pytest.fixture
def editor_user():
    User = get_user_model()

    user = User.objects.create_user(
        username="editor",
        email="editor@example.com",
        password="test-pass",
    )

    profile, _ = UserProfile.objects.get_or_create(user=user)
    profile.role = UserRole.EDITOR
    profile.is_generation_enabled = True
    profile.daily_generation_limit = 1
    profile.active_pipeline_limit = 1
    profile.can_download_media = True
    profile.save(
        update_fields=[
            "role",
            "is_generation_enabled",
            "daily_generation_limit",
            "active_pipeline_limit",
            "can_download_media",
            "updated_at",
        ]
    )

    return user


@pytest.fixture
def admin_user():
    User = get_user_model()

    user = User.objects.create_user(
        username="admin",
        email="admin@example.com",
        password="test-pass",
    )

    profile, _ = UserProfile.objects.get_or_create(user=user)
    profile.role = UserRole.ADMIN
    profile.is_generation_enabled = True
    profile.daily_generation_limit = 999
    profile.active_pipeline_limit = 10
    profile.can_download_media = True
    profile.save(
        update_fields=[
            "role",
            "is_generation_enabled",
            "daily_generation_limit",
            "active_pipeline_limit",
            "can_download_media",
            "updated_at",
        ]
    )

    return user


@pytest.fixture
def viewer_user():
    User = get_user_model()

    user = User.objects.create_user(
        username="viewer",
        email="viewer@example.com",
        password="test-pass",
    )

    profile, _ = UserProfile.objects.get_or_create(user=user)
    profile.role = UserRole.VIEWER
    profile.is_generation_enabled = False
    profile.daily_generation_limit = 0
    profile.active_pipeline_limit = 1
    profile.can_download_media = False
    profile.save(
        update_fields=[
            "role",
            "is_generation_enabled",
            "daily_generation_limit",
            "active_pipeline_limit",
            "can_download_media",
            "updated_at",
        ]
    )

    return user


@pytest.fixture
def content(editor_user):
    return Content.objects.create(
        title="Quota Test Content",
        topic="Daily English",
        language="en",
        level="B1",
        duration_minutes=10,
        created_by=editor_user,
    )


def test_generate_audio_consumes_daily_quota_once(editor_user, content):
    PipelineGenerationQuotaService.consume_for_step_once_or_raise(
        content=content,
        user=editor_user,
        step=PipelineStep.GENERATE_AUDIO,
    )

    usage = UserDailyGenerationUsage.objects.get(user=editor_user)
    assert usage.generation_count == 1

    state = PipelineStateService.get_or_create_for_content(content)
    extra = state.extra or {}

    assert extra["generation_quota_consumed"] is True
    assert extra["generation_quota_consumed_by"] == editor_user.id
    assert extra["generation_quota_step"] == PipelineStep.GENERATE_AUDIO


def test_same_content_does_not_consume_quota_twice(editor_user, content):
    PipelineGenerationQuotaService.consume_for_step_once_or_raise(
        content=content,
        user=editor_user,
        step=PipelineStep.GENERATE_AUDIO,
    )

    PipelineGenerationQuotaService.consume_for_step_once_or_raise(
        content=content,
        user=editor_user,
        step=PipelineStep.RENDER_VIDEO,
    )

    usage = UserDailyGenerationUsage.objects.get(user=editor_user)
    assert usage.generation_count == 1

    state = PipelineStateService.get_or_create_for_content(content)
    extra = state.extra or {}

    # First consuming step should remain the recorded step.
    assert extra["generation_quota_step"] == PipelineStep.GENERATE_AUDIO


def test_second_content_is_blocked_when_daily_quota_exceeded(editor_user, content):
    PipelineGenerationQuotaService.consume_for_step_once_or_raise(
        content=content,
        user=editor_user,
        step=PipelineStep.GENERATE_AUDIO,
    )

    second_content = Content.objects.create(
        title="Second Quota Test Content",
        topic="Another Topic",
        language="en",
        level="B1",
        duration_minutes=10,
        created_by=editor_user,
    )

    with pytest.raises(PipelineGenerationQuotaExceeded) as exc_info:
        PipelineGenerationQuotaService.consume_for_step_once_or_raise(
            content=second_content,
            user=editor_user,
            step=PipelineStep.GENERATE_AUDIO,
        )

    assert exc_info.value.result.reason == "daily_generation_limit_exceeded"
    assert exc_info.value.result.daily_limit == 1
    assert exc_info.value.result.remaining == 0

    usage = UserDailyGenerationUsage.objects.get(user=editor_user)
    assert usage.generation_count == 1


def test_admin_does_not_consume_daily_quota(admin_user, content):
    content.created_by = admin_user
    content.save(update_fields=["created_by", "updated_at"])

    PipelineGenerationQuotaService.consume_for_step_once_or_raise(
        content=content,
        user=admin_user,
        step=PipelineStep.GENERATE_AUDIO,
    )

    assert not UserDailyGenerationUsage.objects.filter(user=admin_user).exists()

    state = PipelineStateService.get_or_create_for_content(content)
    extra = state.extra or {}

    assert "generation_quota_consumed" not in extra


def test_viewer_cannot_consume_generation_quota(viewer_user, content):
    content.created_by = viewer_user
    content.save(update_fields=["created_by", "updated_at"])

    with pytest.raises(PipelineGenerationQuotaExceeded) as exc_info:
        PipelineGenerationQuotaService.consume_for_step_once_or_raise(
            content=content,
            user=viewer_user,
            step=PipelineStep.GENERATE_AUDIO,
        )

    assert exc_info.value.result.reason in {
        "viewer_cannot_generate",
        "generation_disabled",
    }

    assert not UserDailyGenerationUsage.objects.filter(user=viewer_user).exists()


def test_non_quota_step_does_not_consume_quota(editor_user, content):
    PipelineGenerationQuotaService.consume_for_step_once_or_raise(
        content=content,
        user=editor_user,
        step=PipelineStep.GENERATE_SUBTITLE,
    )

    assert not UserDailyGenerationUsage.objects.filter(user=editor_user).exists()

    state = PipelineStateService.get_or_create_for_content(content)
    extra = state.extra or {}

    assert "generation_quota_consumed" not in extra