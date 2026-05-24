from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("content", "0004_move_contentshort_to_short_state"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.CreateModel(
                    name="ContentShort",
                    fields=[
                        (
                            "id",
                            models.BigAutoField(
                                auto_created=True,
                                primary_key=True,
                                serialize=False,
                                verbose_name="ID",
                            ),
                        ),
                        (
                            "short_type",
                            models.CharField(
                                choices=[
                                    ("daily_expression", "Daily Expression"),
                                    ("vocabulary", "Vocabulary"),
                                    ("grammar", "Grammar"),
                                    ("useful_expression", "Useful Expression"),
                                ],
                                default="daily_expression",
                                max_length=50,
                            ),
                        ),
                        (
                            "language_code",
                            models.CharField(default="en", max_length=10),
                        ),
                        ("title", models.CharField(max_length=255)),
                        ("script", models.JSONField(blank=True, default=dict)),
                        ("segments", models.JSONField(blank=True, default=list)),
                        ("duration_seconds", models.PositiveIntegerField(default=60)),
                        (
                            "audio_path",
                            models.CharField(
                                blank=True,
                                max_length=255,
                                null=True,
                            ),
                        ),
                        (
                            "video_path",
                            models.CharField(
                                blank=True,
                                max_length=255,
                                null=True,
                            ),
                        ),
                        (
                            "status",
                            models.CharField(
                                choices=[
                                    ("draft", "Draft"),
                                    ("rendering", "Rendering"),
                                    ("done", "Done"),
                                    ("failed", "Failed"),
                                ],
                                default="draft",
                                max_length=50,
                            ),
                        ),
                        (
                            "error_message",
                            models.TextField(blank=True, null=True),
                        ),
                        ("created_at", models.DateTimeField(auto_now_add=True)),
                        ("updated_at", models.DateTimeField(auto_now=True)),
                        (
                            "content",
                            models.ForeignKey(
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name="shorts",
                                to="content.content",
                            ),
                        ),
                    ],
                    options={
                        "db_table": "content_contentshort",
                        "ordering": ["-created_at"],
                    },
                ),
            ],
        ),
    ]