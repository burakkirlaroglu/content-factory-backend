from django.contrib import admin

from apps.content.models import (
    Content,
)



@admin.register(Content)
class ContentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "language",
        "level",
        "duration_minutes",
        "status",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "language",
        "level",
        "status",
        "created_at",
    )

    search_fields = (
        "title",
        "topic",
    )

    readonly_fields = (
        "scene",
        "dialogue",
        "timeline",
        "vocabulary",
        "grammar_notes",
        "useful_expressions",
        "audio_path",
        "subtitle_path",
        "video_path",
        "youtube_title",
        "youtube_description",
        "youtube_tags",
        "youtube_video_id",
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
                    "status",
                )
            },
        ),
        (
            "Final AI Output",
            {
                "fields": (
                    "scene",
                    "dialogue",
                    "timeline",
                    "vocabulary",
                    "grammar_notes",
                    "useful_expressions",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            "Media",
            {
                "fields": (
                    "audio_path",
                    "subtitle_path",
                    "video_path",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            "YouTube",
            {
                "fields": (
                    "youtube_title",
                    "youtube_description",
                    "youtube_tags",
                    "youtube_video_id",
                ),
                "classes": ("collapse",),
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
