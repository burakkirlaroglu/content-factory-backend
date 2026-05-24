# apps/accounts/admin.py

from django.contrib import admin

from apps.accounts.models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "role",
        "is_generation_enabled",
        "tts_monthly_limit",
        "llm_monthly_limit",
        "created_at",
    )
    list_filter = (
        "role",
        "is_generation_enabled",
    )
    search_fields = (
        "user__username",
        "user__email",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
    )