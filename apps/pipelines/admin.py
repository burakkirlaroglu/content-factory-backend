from django.contrib import admin

from apps.pipelines.models import ContentPipelineEvent


@admin.register(ContentPipelineEvent)
class ContentPipelineEventAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "content",
        "section",
        "status",
        "created_at",
    ]
    list_filter = [
        "status",
        "created_at",
    ]
    search_fields = [
        "content__title",
        "status",
        "message",
    ]
    readonly_fields = [
        "metadata",
        "created_at",
    ]