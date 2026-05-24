from django.contrib import admin

from apps.media.models import ContentMediaAsset


@admin.register(ContentMediaAsset)
class ContentMediaAssetAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "content",
        "audio_path",
        "subtitle_path",
        "video_path",
        "created_at",
    ]
    search_fields = [
        "content__title",
        "audio_path",
        "subtitle_path",
        "video_path",
    ]
    readonly_fields = [
        "created_at",
        "updated_at",
    ]