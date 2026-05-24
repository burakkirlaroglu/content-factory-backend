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
                    name="ContentEpisodePlan",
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
                        ("scene", models.TextField(blank=True, null=True)),
                        ("episode_goal", models.TextField(blank=True, null=True)),
                        ("target_word_count", models.PositiveIntegerField(default=0)),
                        ("target_section_count", models.PositiveIntegerField(default=0)),
                        ("raw_plan", models.JSONField(blank=True, default=dict)),
                        (
                            "status",
                            models.CharField(
                                choices=[
                                    ("pending", "Pending"),
                                    ("generated", "Generated"),
                                    ("failed", "Failed"),
                                ],
                                default="pending",
                                max_length=50,
                            ),
                        ),
                        ("error_message", models.TextField(blank=True, null=True)),
                        ("created_at", models.DateTimeField(auto_now_add=True)),
                        ("updated_at", models.DateTimeField(auto_now=True)),
                        (
                            "content",
                            models.OneToOneField(
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name="episode_plan",
                                to="content.content",
                            ),
                        ),
                    ],
                    options={
                        "db_table": "content_contentepisodeplan",
                        "verbose_name": "Content Episode Plan",
                        "verbose_name_plural": "Content Episode Plans",
                    },
                ),
                migrations.CreateModel(
                    name="ContentSection",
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
                        ("index", models.PositiveIntegerField()),
                        ("name", models.CharField(max_length=255)),
                        ("goal", models.TextField(blank=True, null=True)),
                        ("conversation_progression", models.TextField(blank=True, null=True)),
                        ("concrete_progress", models.TextField(blank=True, null=True)),
                        ("transition_from_previous", models.TextField(blank=True, null=True)),
                        ("target_words", models.PositiveIntegerField(default=0)),
                        ("target_turns", models.PositiveIntegerField(default=0)),
                        ("new_information", models.JSONField(blank=True, default=list)),
                        ("must_include_naturally", models.JSONField(blank=True, default=list)),
                        ("avoid_repeating", models.JSONField(blank=True, default=list)),
                        ("rules", models.JSONField(blank=True, default=list)),
                        ("dialogue", models.JSONField(blank=True, default=list)),
                        ("word_count", models.PositiveIntegerField(default=0)),
                        ("turn_count", models.PositiveIntegerField(default=0)),
                        ("review", models.JSONField(blank=True, default=dict)),
                        ("review_score", models.PositiveIntegerField(blank=True, null=True)),
                        ("review_passes", models.BooleanField(blank=True, null=True)),
                        (
                            "status",
                            models.CharField(
                                choices=[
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
                                ],
                                default="pending",
                                max_length=50,
                            ),
                        ),
                        ("generation_attempts", models.PositiveIntegerField(default=0)),
                        ("rewrite_attempts", models.PositiveIntegerField(default=0)),
                        ("error_message", models.TextField(blank=True, null=True)),
                        ("created_at", models.DateTimeField(auto_now_add=True)),
                        ("updated_at", models.DateTimeField(auto_now=True)),
                        (
                            "content",
                            models.ForeignKey(
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name="sections",
                                to="content.content",
                            ),
                        ),
                        (
                            "plan",
                            models.ForeignKey(
                                blank=True,
                                null=True,
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name="sections",
                                to="scripts.contentepisodeplan",
                            ),
                        ),
                    ],
                    options={
                        "db_table": "content_contentsection",
                        "ordering": ["index"],
                        "constraints": [
                            models.UniqueConstraint(
                                fields=("content", "index"),
                                name="unique_content_section_index",
                            )
                        ],
                    },
                ),
            ],
        ),
    ]