# apps/exports/models.py

from django.db import models


class ContentExportMetadata(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        GENERATED = "generated", "Generated"
        FAILED = "failed", "Failed"

    content = models.OneToOneField(
        "content.Content",
        on_delete=models.CASCADE,
        related_name="export_metadata",
    )

    title = models.CharField(max_length=255, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    tags = models.JSONField(default=list, blank=True)

    status = models.CharField(
        max_length=50,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    error_message = models.TextField(null=True, blank=True)
    extra = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Content Export Metadata"
        verbose_name_plural = "Content Export Metadata"

    def __str__(self):
        return f"Export Metadata for Content #{self.content_id}"