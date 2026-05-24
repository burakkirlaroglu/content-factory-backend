from django.contrib import admin

from apps.learning.models import ContentLearningData, ContentLearningPost


@admin.register(ContentLearningData)
class ContentLearningDataAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "content",
        "created_at",
        "updated_at",
    ]
    search_fields = [
        "content__title",
        "content__topic",
    ]
    readonly_fields = [
        "created_at",
        "updated_at",
    ]


@admin.register(ContentLearningPost)
class ContentLearningPostAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "content",
        "post_type",
        "language_code",
        "status",
        "source_key",
        "created_at",
    ]
    list_filter = [
        "post_type",
        "language_code",
        "status",
        "created_at",
    ]
    search_fields = [
        "title",
        "body",
        "source_key",
        "content__title",
    ]
    readonly_fields = [
        "source_key",
        "extra",
        "created_at",
        "updated_at",
    ]