from django.contrib import admin

from apps.publishing.models import ContentYouTubePublication


@admin.register(ContentYouTubePublication)
class ContentYouTubePublicationAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "content",
        "status",
        "video_id",
        "uploaded_at",
        "created_at",
    ]
    list_filter = [
        "status",
        "uploaded_at",
        "created_at",
    ]
    search_fields = [
        "content__title",
        "title",
        "description",
        "video_id",
    ]
    readonly_fields = [
        "video_id",
        "url",
        "status",
        "error_message",
        "uploaded_at",
        "extra",
        "created_at",
        "updated_at",
    ]