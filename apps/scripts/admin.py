from django.contrib import admin

from apps.scripts.models import (
    ContentEpisodePlan,
    ContentScript,
    ContentSection,
)


@admin.register(ContentScript)
class ContentScriptAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "content",
        "source_type",
        "created_at",
        "updated_at",
    ]
    list_filter = [
        "source_type",
        "created_at",
    ]
    search_fields = [
        "content__title",
        "content__topic",
        "scene",
    ]
    readonly_fields = [
        "dialogue",
        "timeline",
        "manual_conversation_payload",
        "extra",
        "created_at",
        "updated_at",
    ]


@admin.register(ContentEpisodePlan)
class ContentEpisodePlanAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "content",
        "status",
        "target_word_count",
        "target_section_count",
        "created_at",
    ]
    list_filter = [
        "status",
        "created_at",
    ]
    search_fields = [
        "content__title",
        "content__topic",
        "episode_goal",
    ]
    readonly_fields = [
        "raw_plan",
        "created_at",
        "updated_at",
    ]


@admin.register(ContentSection)
class ContentSectionAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "content",
        "index",
        "name",
        "status",
        "word_count",
        "turn_count",
        "review_score",
        "review_passes",
        "created_at",
    ]
    list_filter = [
        "status",
        "review_passes",
        "created_at",
    ]
    search_fields = [
        "content__title",
        "content__topic",
        "name",
        "goal",
    ]
    readonly_fields = [
        "dialogue",
        "review",
        "created_at",
        "updated_at",
    ]