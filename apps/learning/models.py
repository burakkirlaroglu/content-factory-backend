from django.db import models


class ContentLearningData(models.Model):
    content = models.OneToOneField(
        "content.Content",
        on_delete=models.CASCADE,
        related_name="learning_data",
    )

    vocabulary = models.JSONField(default=list, blank=True)
    grammar_notes = models.JSONField(default=list, blank=True)
    useful_expressions = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Content Learning Data"
        verbose_name_plural = "Content Learning Data"

    def __str__(self):
        return f"Learning Data for Content #{self.content_id}"


class ContentLearningPost(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        READY = "ready", "Ready"
        PUBLISHED = "published", "Published"
        ARCHIVED = "archived", "Archived"

    class PostType(models.TextChoices):
        DAILY_EXPRESSION = "daily_expression", "Daily Expression"
        VOCABULARY = "vocabulary", "Vocabulary"
        GRAMMAR_NOTE = "grammar_note", "Grammar Note"

    content = models.ForeignKey(
        "content.Content",
        on_delete=models.CASCADE,
        related_name="learning_posts",
    )

    post_type = models.CharField(
        max_length=50,
        choices=PostType.choices,
    )

    language_code = models.CharField(max_length=10, default="en")

    title = models.CharField(max_length=255)
    body = models.TextField()

    source_key = models.CharField(max_length=255)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.READY,
    )

    extra = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # Eski content app tablosunu kullanıyoruz.
        # Eğer eski tablo adın farklıysa burayı değiştir.
        db_table = "content_contentlearningpost"
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["content", "language_code", "source_key"],
                name="learning_post_source_idx",
            ),
            models.Index(
                fields=["content", "status"],
                name="learning_post_status_idx",
            ),
        ]

    def __str__(self):
        return f"{self.post_type} - {self.title}"