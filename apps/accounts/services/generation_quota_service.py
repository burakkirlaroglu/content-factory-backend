# apps/accounts/services/generation_quota_service.py

from __future__ import annotations

from dataclasses import dataclass

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import UserDailyGenerationUsage, UserProfile, UserRole


@dataclass(frozen=True)
class GenerationQuotaResult:
    allowed: bool
    reason: str | None = None
    daily_limit: int | None = None
    used: int | None = None
    remaining: int | None = None


class GenerationQuotaExceededError(Exception):
    def __init__(
        self,
        reason: str,
        *,
        daily_limit: int | None = None,
        used: int | None = None,
        remaining: int | None = None,
    ):
        self.reason = reason
        self.daily_limit = daily_limit
        self.used = used
        self.remaining = remaining

        super().__init__(reason)


class GenerationQuotaService:
    @classmethod
    def check_can_generate(cls, user) -> GenerationQuotaResult:
        if not user or not user.is_authenticated:
            return GenerationQuotaResult(
                allowed=False,
                reason="authentication_required",
                daily_limit=0,
                used=0,
                remaining=0,
            )

        profile = cls._get_profile(user)

        if profile.role == UserRole.ADMIN:
            return GenerationQuotaResult(
                allowed=True,
                reason=None,
                daily_limit=None,
                used=None,
                remaining=None,
            )

        if profile.role == UserRole.VIEWER:
            return GenerationQuotaResult(
                allowed=False,
                reason="viewer_cannot_generate",
                daily_limit=0,
                used=0,
                remaining=0,
            )

        if not profile.is_generation_enabled:
            return GenerationQuotaResult(
                allowed=False,
                reason="generation_disabled",
                daily_limit=profile.daily_generation_limit,
                used=0,
                remaining=0,
            )

        today = timezone.localdate()

        usage, _ = UserDailyGenerationUsage.objects.get_or_create(
            user=user,
            date=today,
            defaults={"generation_count": 0},
        )

        limit = profile.daily_generation_limit
        used = usage.generation_count
        remaining = max(limit - used, 0)

        if used >= limit:
            return GenerationQuotaResult(
                allowed=False,
                reason="daily_generation_limit_exceeded",
                daily_limit=limit,
                used=used,
                remaining=0,
            )

        return GenerationQuotaResult(
            allowed=True,
            reason=None,
            daily_limit=limit,
            used=used,
            remaining=remaining,
        )

    @classmethod
    @transaction.atomic
    def consume_generation(cls, user) -> GenerationQuotaResult:
        """
        Consume one daily generation right.

        Call this only after:
        - permission passed
        - payload/schema validation passed
        - safety validation passed
        - generation is really accepted
        """
        check = cls.check_can_generate(user)

        if not check.allowed:
            raise GenerationQuotaExceededError(
                check.reason or "generation_not_allowed",
                daily_limit=check.daily_limit,
                used=check.used,
                remaining=check.remaining,
            )

        profile = cls._get_profile(user)

        if profile.role == UserRole.ADMIN:
            return GenerationQuotaResult(
                allowed=True,
                reason=None,
                daily_limit=None,
                used=None,
                remaining=None,
            )

        today = timezone.localdate()

        usage, _ = UserDailyGenerationUsage.objects.select_for_update().get_or_create(
            user=user,
            date=today,
            defaults={"generation_count": 0},
        )

        limit = profile.daily_generation_limit

        if usage.generation_count >= limit:
            raise GenerationQuotaExceededError(
                "daily_generation_limit_exceeded",
                daily_limit=limit,
                used=usage.generation_count,
                remaining=0,
            )

        usage.generation_count += 1
        usage.save(update_fields=["generation_count", "updated_at"])

        used = usage.generation_count
        remaining = max(limit - used, 0)

        return GenerationQuotaResult(
            allowed=True,
            reason=None,
            daily_limit=limit,
            used=used,
            remaining=remaining,
        )

    @classmethod
    def get_today_usage(cls, user) -> GenerationQuotaResult:
        if not user or not user.is_authenticated:
            return GenerationQuotaResult(
                allowed=False,
                reason="authentication_required",
                daily_limit=0,
                used=0,
                remaining=0,
            )

        profile = cls._get_profile(user)

        if profile.role == UserRole.ADMIN:
            return GenerationQuotaResult(
                allowed=True,
                reason=None,
                daily_limit=None,
                used=None,
                remaining=None,
            )

        today = timezone.localdate()

        usage, _ = UserDailyGenerationUsage.objects.get_or_create(
            user=user,
            date=today,
            defaults={"generation_count": 0},
        )

        limit = profile.daily_generation_limit
        used = usage.generation_count
        remaining = max(limit - used, 0)

        return GenerationQuotaResult(
            allowed=used < limit and profile.is_generation_enabled,
            reason=None if used < limit else "daily_generation_limit_exceeded",
            daily_limit=limit,
            used=used,
            remaining=remaining,
        )

    @staticmethod
    def _get_profile(user) -> UserProfile:
        profile, _ = UserProfile.objects.get_or_create(user=user)
        return profile