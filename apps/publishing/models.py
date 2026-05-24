"""
Publishing domain models will be added later.

Current transition state:
- YouTube metadata fields are still stored on apps.content.models.Content
- Publishing services live in apps.publishing.services
"""

from django.db import models


class ContentYouTubePublication(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        METADATA_GENERATED = "metadata_generated", "Metadata Generated"
        UPLOADING = "uploading", "Uploading"
        UPLOADED = "uploaded", "Uploaded"
        FAILED = "failed", "Failed"

    content = models.OneToOneField(
        "content.Content",
        on_delete=models.CASCADE,
        related_name="youtube_publication",
    )

    title = models.CharField(max_length=255, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    tags = models.JSONField(default=list, blank=True)

    video_id = models.CharField(max_length=255, null=True, blank=True)
    url = models.URLField(max_length=500, null=True, blank=True)

    status = models.CharField(
        max_length=50,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    error_message = models.TextField(null=True, blank=True)
    uploaded_at = models.DateTimeField(null=True, blank=True)

    extra = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Content YouTube Publication"
        verbose_name_plural = "Content YouTube Publications"

    def __str__(self):
        return f"YouTube Publication for Content #{self.content_id}"