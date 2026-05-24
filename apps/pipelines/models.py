from django.db import models


class ContentPipelineEvent(models.Model):
    content = models.ForeignKey(
        "content.Content",
        on_delete=models.CASCADE,
        related_name="pipeline_events",
    )

    section = models.ForeignKey(
        "scripts.ContentSection",
        on_delete=models.SET_NULL,
        related_name="pipeline_events",
        null=True,
        blank=True,
    )

    status = models.CharField(max_length=50)
    message = models.TextField(null=True, blank=True)

    metadata = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "content_contentpipelineevent"
        ordering = ["created_at"]

    def __str__(self):
        if self.section_id:
            return f"{self.content_id} - Section {self.section.index} - {self.status}"

        return f"{self.content_id} - {self.status}"


from django.db import models


class ContentPipelineState(models.Model):
    content = models.OneToOneField(
        "content.Content",
        on_delete=models.CASCADE,
        related_name="pipeline_state",
    )

    current_step = models.CharField(
        max_length=100,
        null=True,
        blank=True,
    )
    last_completed_step = models.CharField(
        max_length=100,
        null=True,
        blank=True,
    )

    script_quality_passed = models.BooleanField(default=False)
    script_quality_checked_at = models.DateTimeField(null=True, blank=True)

    script_regeneration_attempts = models.PositiveIntegerField(default=0)
    max_script_regeneration_attempts = models.PositiveIntegerField(default=2)

    quality_override_approved = models.BooleanField(default=False)
    quality_override_approved_at = models.DateTimeField(null=True, blank=True)

    audio_approved = models.BooleanField(default=False)
    audio_approved_at = models.DateTimeField(null=True, blank=True)
    audio_approved_by = models.CharField(max_length=255, null=True, blank=True)

    resume_requested_at = models.DateTimeField(null=True, blank=True)

    last_error = models.TextField(null=True, blank=True)

    extra = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Content Pipeline State"
        verbose_name_plural = "Content Pipeline States"

    def __str__(self):
        return f"Pipeline State for Content #{self.content_id}"