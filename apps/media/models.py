from django.db import models


class ContentMediaAsset(models.Model):
    content = models.OneToOneField(
        "content.Content",
        on_delete=models.CASCADE,
        related_name="media_asset",
    )

    audio_path = models.CharField(max_length=500, null=True, blank=True)
    subtitle_path = models.CharField(max_length=500, null=True, blank=True)
    video_path = models.CharField(max_length=500, null=True, blank=True)
    thumbnail_path = models.CharField(max_length=500, null=True, blank=True)

    duration_seconds = models.FloatField(null=True, blank=True)

    extra = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Content Media Asset"
        verbose_name_plural = "Content Media Assets"

    def __str__(self):
        return f"Media Asset for Content #{self.content_id}"