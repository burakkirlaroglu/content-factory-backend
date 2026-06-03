from django.contrib import admin

from apps.publishing.models import ContentExportMetadata


@admin.register(ContentExportMetadata)
class ContentExportMetadataAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "content",
        "status",
        "created_at",
        "updated_at",
    ]
    list_filter = [
        "status",
        "created_at",
        "updated_at",
    ]
    search_fields = [
        "content__title",
        "title",
        "description",
    ]
    readonly_fields = [
        "status",
        "error_message",
        "extra",
        "created_at",
        "updated_at",
    ]