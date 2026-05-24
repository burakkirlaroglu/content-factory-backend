# apps/settings/models.py

from django.db import models


class AppSetting(models.Model):
    class SettingKey(models.TextChoices):
        TTS_MODE = "tts_mode", "TTS Mode"

    key = models.CharField(
        max_length=100,
        choices=SettingKey.choices,
        unique=True,
    )

    value = models.CharField(
        max_length=255,
    )

    description = models.TextField(
        blank=True,
        default="",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        db_table = "app_settings"
        ordering = ["key"]

    def __str__(self):
        return f"{self.key}={self.value}"