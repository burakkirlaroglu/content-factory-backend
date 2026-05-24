# conftest.py

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.accounts.models import UserProfile, UserRole


@pytest.fixture
def api_client():
    return APIClient()


def create_user_with_profile(
    *,
    username: str,
    role: str,
    is_generation_enabled: bool = False,
    is_staff: bool = False,
    is_superuser: bool = False,
):
    User = get_user_model()

    user = User.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password="testpass123",
        is_staff=is_staff,
        is_superuser=is_superuser,
    )

    profile, _ = UserProfile.objects.get_or_create(user=user)
    profile.role = role
    profile.is_generation_enabled = is_generation_enabled
    profile.save(
        update_fields=[
            "role",
            "is_generation_enabled",
            "updated_at",
        ]
    )

    user.refresh_from_db()

    return user


@pytest.fixture
def admin_user(db):
    return create_user_with_profile(
        username="admin_user",
        role=UserRole.ADMIN,
        is_generation_enabled=True,
        is_staff=True,
        is_superuser=True,
    )


@pytest.fixture
def editor_user(db):
    return create_user_with_profile(
        username="editor_user",
        role=UserRole.EDITOR,
        is_generation_enabled=True,
    )


@pytest.fixture
def editor_without_generation_user(db):
    return create_user_with_profile(
        username="editor_without_generation_user",
        role=UserRole.EDITOR,
        is_generation_enabled=False,
    )


@pytest.fixture
def viewer_user(db):
    return create_user_with_profile(
        username="viewer_user",
        role=UserRole.VIEWER,
        is_generation_enabled=False,
    )


@pytest.fixture
def admin_client(admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    return client


@pytest.fixture
def editor_client(editor_user):
    client = APIClient()
    client.force_authenticate(user=editor_user)
    return client


@pytest.fixture
def editor_without_generation_client(editor_without_generation_user):
    client = APIClient()
    client.force_authenticate(user=editor_without_generation_user)
    return client


@pytest.fixture
def viewer_client(viewer_user):
    client = APIClient()
    client.force_authenticate(user=viewer_user)
    return client