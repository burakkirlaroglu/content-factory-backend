# apps/content/admin.py

from django.contrib import admin

from apps.content.models import Content


@admin.register(Content)
class ContentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "language",
        "level",
        "duration_minutes",
        "target_word_count",
        "pipeline_type",
        "status",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "language",
        "level",
        "pipeline_type",
        "status",
        "created_at",
    )

    search_fields = (
        "title",
        "topic",
    )

    readonly_fields = (
        "error_message",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Basic",
            {
                "fields": (
                    "title",
                    "topic",
                    "language",
                    "level",
                    "duration_minutes",
                    "target_word_count",
                )
            },
        ),
        (
            "Pipeline",
            {
                "fields": (
                    "pipeline_type",
                    "status",
                )
            },
        ),
        (
            "System",
            {
                "fields": (
                    "error_message",
                    "created_at",
                    "updated_at",
                ),
                "classes": ("collapse",),
            },
        ),
    )