# apps/content/admin.py

from django.contrib import admin

from apps.content.models import Content


@admin.register(Content)
class ContentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "created_by",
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
        "created_by__username",
        "created_by__email",
    )

    readonly_fields = (
        "created_by",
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
                    "created_by",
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