# apps/analytics/models.py

from django.db import models


class YouTubeVideoAnalyticsSnapshot(models.Model):
    content = models.ForeignKey(
        "content.Content",
        on_delete=models.CASCADE,
        related_name="youtube_analytics_snapshots",
    )

    youtube_video_id = models.CharField(max_length=100)

    view_count = models.PositiveBigIntegerField(default=0)
    like_count = models.PositiveBigIntegerField(default=0)
    comment_count = models.PositiveBigIntegerField(default=0)

    estimated_minutes_watched = models.FloatField(null=True, blank=True)
    average_view_duration_seconds = models.FloatField(null=True, blank=True)
    average_view_percentage = models.FloatField(null=True, blank=True)
    subscribers_gained = models.IntegerField(null=True, blank=True)

    collected_at = models.DateTimeField(auto_now_add=True)

    raw_payload = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "analytics_youtube_video_snapshot"
        ordering = ["-collected_at"]
        indexes = [
            models.Index(fields=["content", "-collected_at"]),
            models.Index(fields=["youtube_video_id", "-collected_at"]),
        ]

    def __str__(self):
        return f"Video analytics {self.youtube_video_id} @ {self.collected_at}"


class YouTubeShortAnalyticsSnapshot(models.Model):
    short = models.ForeignKey(
        "short.ContentShort",
        on_delete=models.CASCADE,
        related_name="youtube_analytics_snapshots",
    )

    youtube_video_id = models.CharField(max_length=100)

    view_count = models.PositiveBigIntegerField(default=0)
    like_count = models.PositiveBigIntegerField(default=0)
    comment_count = models.PositiveBigIntegerField(default=0)

    estimated_minutes_watched = models.FloatField(null=True, blank=True)
    average_view_duration_seconds = models.FloatField(null=True, blank=True)
    average_view_percentage = models.FloatField(null=True, blank=True)
    subscribers_gained = models.IntegerField(null=True, blank=True)

    collected_at = models.DateTimeField(auto_now_add=True)

    raw_payload = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "analytics_youtube_short_snapshot"
        ordering = ["-collected_at"]
        indexes = [
            models.Index(fields=["short", "-collected_at"]),
            models.Index(fields=["youtube_video_id", "-collected_at"]),
        ]

    def __str__(self):
        return f"Short analytics {self.youtube_video_id} @ {self.collected_at}"