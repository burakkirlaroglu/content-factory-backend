from __future__ import annotations

from dataclasses import dataclass

from django.utils import timezone

from apps.accounts.models import UserProfile, UserRole
from apps.accounts.services.generation_quota_service import (
    GenerationQuotaExceededError,
    GenerationQuotaService,
)
from apps.content.constants import PipelineStep
from apps.pipelines.services.pipeline_state_service import PipelineStateService


@dataclass(frozen=True)
class PipelineQuotaBlockResult:
    reason: str
    daily_limit: int | None = None
    used: int | None = None
    remaining: int | None = None


class PipelineGenerationQuotaExceeded(Exception):
    def __init__(self, result: PipelineQuotaBlockResult):
        self.result = result
        super().__init__(result.reason)


class PipelineGenerationQuotaService:
    """
    Consumes generation quota only for expensive pipeline steps.

    Important:
    - This service is pipeline-aware.
    - It prevents consuming quota multiple times for the same content.
    - It should be called after PipelineOrchestratorService.decide_next_step()
      and before scheduling the selected task.
    """

    QUOTA_CONSUMING_STEPS = {
        PipelineStep.GENERATE_AUDIO,
        PipelineStep.RENDER_VIDEO,
    }

    QUOTA_CONSUMED_KEY = "generation_quota_consumed"

    @classmethod
    def consume_for_step_once_or_raise(
        cls,
        *,
        content,
        user,
        step: str,
    ) -> None:
        if step not in cls.QUOTA_CONSUMING_STEPS:
            return

        if user is None:
            raise PipelineGenerationQuotaExceeded(
                PipelineQuotaBlockResult(
                    reason="content_owner_missing",
                    daily_limit=0,
                    used=0,
                    remaining=0,
                )
            )

        # Admin bypass: admin generation should not consume quota
        # and should not mark pipeline_state.extra as consumed.
        profile = UserProfile.objects.filter(user=user).only("role").first()

        if profile and profile.role == UserRole.ADMIN:
            return

        state = PipelineStateService.get_or_create_for_content(content)
        extra = state.extra or {}

        # Same content should not consume quota multiple times on resume/retry.
        if extra.get(cls.QUOTA_CONSUMED_KEY):
            return

        try:
            quota_result = GenerationQuotaService.consume_generation(user)
        except GenerationQuotaExceededError as exc:
            raise PipelineGenerationQuotaExceeded(
                PipelineQuotaBlockResult(
                    reason=exc.reason,
                    daily_limit=exc.daily_limit,
                    used=exc.used,
                    remaining=exc.remaining,
                )
            ) from exc

        extra[cls.QUOTA_CONSUMED_KEY] = True
        extra["generation_quota_consumed_at"] = timezone.now().isoformat()
        extra["generation_quota_consumed_by"] = user.id
        extra["generation_quota_remaining"] = quota_result.remaining
        extra["generation_quota_step"] = step

        state.extra = extra
        state.save(update_fields=["extra", "updated_at"])