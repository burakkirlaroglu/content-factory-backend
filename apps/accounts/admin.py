# apps/accounts/admin.py

from __future__ import annotations

from django.contrib import admin

from apps.accounts.models import UserDailyGenerationUsage, UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "role",
        "is_generation_enabled",
        "daily_generation_limit",
        "active_pipeline_limit",
        "can_download_media",
        "tts_monthly_limit",
        "llm_monthly_limit",
        "created_at",
        "updated_at",
    )
    list_filter = (
        "role",
        "is_generation_enabled",
        "can_download_media",
    )
    search_fields = (
        "user__username",
        "user__email",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
    )


@admin.register(UserDailyGenerationUsage)
class UserDailyGenerationUsageAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "date",
        "generation_count",
        "created_at",
        "updated_at",
    )
    list_filter = (
        "date",
    )
    search_fields = (
        "user__username",
        "user__email",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
    )
