from django.contrib import admin

from apps.short.models import ContentShort


@admin.register(ContentShort)
class ContentShortAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "content",
        "short_type",
        "language_code",
        "duration_seconds",
        "status",
        "created_at",
    ]
    list_filter = [
        "short_type",
        "language_code",
        "status",
        "created_at",
    ]
    search_fields = [
        "title",
        "content__title",
    ]
    readonly_fields = [
        "script",
        "segments",
        "audio_path",
        "video_path",
        "error_message",
        "created_at",
        "updated_at",
    ]