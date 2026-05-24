# apps/accounts/models.py

from django.conf import settings
from django.db import models


class UserRole(models.TextChoices):
    ADMIN = "admin", "Admin"
    EDITOR = "editor", "Editor"
    VIEWER = "viewer", "Viewer"


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )

    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.VIEWER,
    )

    is_generation_enabled = models.BooleanField(
        default=False,
        help_text="Controls whether the user can trigger generation endpoints.",
    )

    tts_monthly_limit = models.PositiveIntegerField(
        default=0,
        help_text="Reserved for future TTS usage limits.",
    )

    llm_monthly_limit = models.PositiveIntegerField(
        default=0,
        help_text="Reserved for future LLM usage limits.",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "User profile"
        verbose_name_plural = "User profiles"

    def __str__(self):
        return f"{self.user.username} ({self.role})"