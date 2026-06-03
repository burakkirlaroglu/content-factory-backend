# apps/content/models.py

from django.conf import settings
from django.db import models


class Content(models.Model):
    # ---------- BASIC ----------
    LANGUAGE_CHOICES = (
        ("english", "English"),
        ("arabic", "Arabic"),
        ("deutsch", "Deutsch"),
    )

    LEVEL_CHOICES = (
        ("A1", "Beginner"),
        ("A2", "Elementary"),
        ("B1", "Intermediate"),
        ("B2", "Upper Intermediate"),
        ("C1", "Advanced"),
    )

    PIPELINE_TYPE_CHOICES = (
        ("full_auto", "Full Auto"),
        ("manual_conversation", "Manual Conversation"),
    )

    STATUS_CHOICES = (
        ("pending", "Pending"),

        # Manual flow
        ("waiting_manual_conversation", "Waiting Manual Conversation"),
        ("manual_conversation_validating", "Manual Conversation Validating"),
        ("manual_conversation_ready", "Manual Conversation Ready"),

        # Script generation
        ("planning", "Planning"),
        ("plan_generated", "Plan Generated"),
        ("sections_generating", "Sections Generating"),
        ("sections_generated", "Sections Generated"),
        ("dialogue_polishing", "Dialogue Polishing"),
        ("dialogue_generated", "Dialogue Generated"),

        # Script quality gate
        ("script_quality_failed", "Script Quality Failed"),
        ("script_quality_passed", "Script Quality Passed"),

        # Media pipeline
        ("timeline_generated", "Timeline Generated"),
        ("audio_generated", "Audio Generated"),
        ("subtitle_generated", "Subtitle Generated"),
        ("video_rendered", "Video Rendered"),

        # Export
        ("metadata_generated", "Metadata Generated"),
        ("ready_for_export", "Ready For Export"),

        # Final
        ("done", "Done"),
        ("failed", "Failed"),
    )

    title = models.CharField(max_length=255)
    topic = models.CharField(max_length=255)

    language = models.CharField(
        max_length=20,
        choices=LANGUAGE_CHOICES,
    )
    level = models.CharField(
        max_length=10,
        choices=LEVEL_CHOICES,
        default="A2",
    )

    duration_minutes = models.PositiveIntegerField(default=8)
    target_word_count = models.PositiveIntegerField(
        null=True,
        blank=True,
    )

    # ---------- OWNERSHIP ----------
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="contents",
        null=True,
        blank=True,
    )

    # ---------- PIPELINE ----------
    pipeline_type = models.CharField(
        max_length=50,
        choices=PIPELINE_TYPE_CHOICES,
        default="full_auto",
    )

    status = models.CharField(
        max_length=50,
        choices=STATUS_CHOICES,
        default="pending",
    )
    error_message = models.TextField(
        null=True,
        blank=True,
    )

    # ---------- SYSTEM ----------
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # ---------- DEBUG / ADMIN ----------
    def __str__(self):
        return f"{self.title} ({self.language} - {self.level})"