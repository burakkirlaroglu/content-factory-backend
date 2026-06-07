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

    daily_generation_limit = models.PositiveIntegerField(default=0)

    active_pipeline_limit = models.PositiveIntegerField(default=1)

    can_download_media = models.BooleanField(default=False)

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

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    @property
    def is_editor(self) -> bool:
        return self.role == UserRole.EDITOR

    @property
    def is_viewer(self) -> bool:
        return self.role == UserRole.VIEWER

    def __str__(self):
        return f"{self.user.username} ({self.role})"



class UserDailyGenerationUsage(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="daily_generation_usages",
    )

    date = models.DateField()

    generation_count = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "date"],
                name="unique_user_daily_generation_usage",
            )
        ]
        indexes = [
            models.Index(fields=["user", "date"]),
            models.Index(fields=["date"]),
        ]

    def __str__(self) -> str:
        return f"{self.user_id} - {self.date} - {self.generation_count}"