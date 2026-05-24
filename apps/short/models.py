# apps/content/models/shorts.py
# veya ContentShort modelini tuttuğun dosya

from django.db import models


class ContentShort(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        RENDERING = "rendering", "Rendering"
        DONE = "done", "Done"
        FAILED = "failed", "Failed"

    class ShortType(models.TextChoices):
        DAILY_EXPRESSION = "daily_expression", "Daily Expression"
        VOCABULARY = "vocabulary", "Vocabulary"
        GRAMMAR = "grammar", "Grammar"
        USEFUL_EXPRESSION = "useful_expression", "Useful Expression"

    class SourceType(models.TextChoices):
        USEFUL_EXPRESSION = "useful_expression", "Useful Expression"
        VOCABULARY = "vocabulary", "Vocabulary"
        GRAMMAR = "grammar", "Grammar"

    content = models.ForeignKey(
        "content.Content",
        on_delete=models.CASCADE,
        related_name="shorts",
    )

    short_type = models.CharField(
        max_length=50,
        choices=ShortType.choices,
        default=ShortType.DAILY_EXPRESSION,
    )

    language_code = models.CharField(max_length=10, default="en")

    title = models.CharField(max_length=255)
    script = models.JSONField(default=dict, blank=True)
    segments = models.JSONField(default=list, blank=True)

    duration_seconds = models.PositiveIntegerField(default=20)

    source_type = models.CharField(
        max_length=50,
        choices=SourceType.choices,
        blank=True,
        default="",
    )
    source_index = models.PositiveIntegerField(null=True, blank=True)
    source_payload = models.JSONField(default=dict, blank=True)

    audio_path = models.CharField(max_length=255, null=True, blank=True)
    video_path = models.CharField(max_length=255, null=True, blank=True)

    status = models.CharField(
        max_length=50,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    error_message = models.TextField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "content_contentshort"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Short #{self.id} - {self.title}"