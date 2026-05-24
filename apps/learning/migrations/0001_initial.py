from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("content", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="ContentLearningData",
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
                ("vocabulary", models.JSONField(blank=True, default=list)),
                ("grammar_notes", models.JSONField(blank=True, default=list)),
                ("useful_expressions", models.JSONField(blank=True, default=list)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "content",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="learning_data",
                        to="content.content",
                    ),
                ),
            ],
            options={
                "verbose_name": "Content Learning Data",
                "verbose_name_plural": "Content Learning Data",
            },
        ),

        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.CreateModel(
                    name="ContentLearningPost",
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
                            "post_type",
                            models.CharField(
                                choices=[
                                    ("daily_expression", "Daily Expression"),
                                    ("vocabulary", "Vocabulary"),
                                    ("grammar_note", "Grammar Note"),
                                ],
                                max_length=50,
                            ),
                        ),
                        ("language_code", models.CharField(default="en", max_length=10)),
                        ("title", models.CharField(max_length=255)),
                        ("body", models.TextField()),
                        ("source_key", models.CharField(max_length=255)),
                        (
                            "status",
                            models.CharField(
                                choices=[
                                    ("draft", "Draft"),
                                    ("ready", "Ready"),
                                    ("published", "Published"),
                                    ("archived", "Archived"),
                                ],
                                default="ready",
                                max_length=20,
                            ),
                        ),
                        ("extra", models.JSONField(blank=True, default=dict)),
                        ("created_at", models.DateTimeField(auto_now_add=True)),
                        ("updated_at", models.DateTimeField(auto_now=True)),
                        (
                            "content",
                            models.ForeignKey(
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name="learning_posts",
                                to="content.content",
                            ),
                        ),
                    ],
                    options={
                        "db_table": "content_contentlearningpost",
                        "ordering": ["-created_at"],
                        "indexes": [
                            models.Index(
                                fields=["content", "language_code", "source_key"],
                                name="learning_po_content_4ed7a3_idx",
                            ),
                            models.Index(
                                fields=["content", "status"],
                                name="learning_po_content_9a2a42_idx",
                            ),
                        ],
                    },
                ),
            ],
        ),
    ]