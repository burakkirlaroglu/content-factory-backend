"""
Script domain models will be moved here later.

Current transition state:
- ContentEpisodePlan is still in apps.content.models
- ContentSection is still in apps.content.models
- Content.dialogue / Content.timeline still exist as legacy fields

For now, apps.script owns script generation services only.
"""

from django.db import models


class ContentScript(models.Model):
    class SourceType(models.TextChoices):
        MANUAL = "manual", "Manual"
        AI = "ai", "AI"
        MOCK = "mock", "Mock"

    content = models.OneToOneField(
        "content.Content",
        on_delete=models.CASCADE,
        related_name="script",
    )

    scene = models.TextField(null=True, blank=True)

    dialogue = models.JSONField(default=list, blank=True)
    timeline = models.JSONField(default=list, blank=True)

    manual_conversation_payload = models.JSONField(default=dict, blank=True)

    source_type = models.CharField(
        max_length=30,
        choices=SourceType.choices,
        default=SourceType.AI,
    )

    extra = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Content Script"
        verbose_name_plural = "Content Scripts"

    def __str__(self):
        return f"Script for Content #{self.content_id}"

class ContentEpisodePlan(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("generated", "Generated"),
        ("failed", "Failed"),
    )

    content = models.OneToOneField(
        "content.Content",
        on_delete=models.CASCADE,
        related_name="episode_plan",
    )

    scene = models.TextField(null=True, blank=True)
    episode_goal = models.TextField(null=True, blank=True)

    target_word_count = models.PositiveIntegerField(default=0)
    target_section_count = models.PositiveIntegerField(default=0)

    raw_plan = models.JSONField(default=dict, blank=True)

    status = models.CharField(
        max_length=50,
        choices=STATUS_CHOICES,
        default="pending",
    )
    error_message = models.TextField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "content_contentepisodeplan"
        verbose_name = "Content Episode Plan"
        verbose_name_plural = "Content Episode Plans"

    def __str__(self):
        return f"Plan for Content #{self.content_id}"


class ContentSection(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("generating", "Generating"),
        ("generated", "Generated"),
        ("reviewing", "Reviewing"),
        ("review_passed", "Review Passed"),
        ("review_failed", "Review Failed"),
        ("rewriting", "Rewriting"),
        ("ready", "Ready"),
        ("ready_with_warnings", "Ready With Warnings"),
        ("failed", "Failed"),
    )

    content = models.ForeignKey(
        "content.Content",
        on_delete=models.CASCADE,
        related_name="sections",
    )

    plan = models.ForeignKey(
        "scripts.ContentEpisodePlan",
        on_delete=models.CASCADE,
        related_name="sections",
        null=True,
        blank=True,
    )

    index = models.PositiveIntegerField()

    name = models.CharField(max_length=255)
    goal = models.TextField(null=True, blank=True)

    conversation_progression = models.TextField(null=True, blank=True)
    concrete_progress = models.TextField(null=True, blank=True)
    transition_from_previous = models.TextField(null=True, blank=True)

    target_words = models.PositiveIntegerField(default=0)
    target_turns = models.PositiveIntegerField(default=0)

    new_information = models.JSONField(default=list, blank=True)
    must_include_naturally = models.JSONField(default=list, blank=True)
    avoid_repeating = models.JSONField(default=list, blank=True)
    rules = models.JSONField(default=list, blank=True)

    dialogue = models.JSONField(default=list, blank=True)

    word_count = models.PositiveIntegerField(default=0)
    turn_count = models.PositiveIntegerField(default=0)

    review = models.JSONField(default=dict, blank=True)
    review_score = models.PositiveIntegerField(null=True, blank=True)
    review_passes = models.BooleanField(null=True, blank=True)

    status = models.CharField(
        max_length=50,
        choices=STATUS_CHOICES,
        default="pending",
    )

    generation_attempts = models.PositiveIntegerField(default=0)
    rewrite_attempts = models.PositiveIntegerField(default=0)

    error_message = models.TextField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "content_contentsection"
        ordering = ["index"]
        constraints = [
            models.UniqueConstraint(
                fields=["content", "index"],
                name="unique_content_section_index",
            )
        ]

    def __str__(self):
        return f"{self.content_id} - Section {self.index}: {self.name}"