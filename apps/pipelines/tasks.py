# apps/pipelines/tasks.py

import logging

from django.db import transaction

from apps.content.constants import PipelineStep
from apps.content.models import Content
from apps.pipelines.models import ContentPipelineState
from apps.pipelines.services.pipeline_generation_quota_service import PipelineGenerationQuotaService, \
    PipelineGenerationQuotaExceeded
from apps.pipelines.services.pipeline_orchestrator_service import (
    PipelineOrchestratorService,
)
from apps.pipelines.services.pipeline_state_service import PipelineStateService
from config.celery_task_decorators import default_task

logger = logging.getLogger(__name__)


@default_task(bind=True)
def continue_pipeline(self, content_id: int):
    """
    DB-backed pipeline orchestrator.

    This task does not perform heavy work.
    It reads the current DB-backed pipeline state and schedules the next step task.
    """

    task_id = getattr(self.request, "id", None)

    logger.info(
        "Pipeline orchestrator started task=continue_pipeline task_id=%s content_id=%s",
        task_id,
        content_id,
    )

    try:
        content = Content.objects.get(id=content_id)

        with transaction.atomic():
            # Aynı content için iki orchestrator aynı anda karar vermesin.
            ContentPipelineState.objects.select_for_update().get_or_create(
                content=content,
            )

            decision = PipelineOrchestratorService.decide_next_step(content)

            logger.info(
                (
                    "Pipeline decision created "
                    "task=continue_pipeline task_id=%s content_id=%s "
                    "step=%s should_schedule_task=%s reason=%s"
                ),
                task_id,
                content_id,
                decision.step,
                decision.should_schedule_task,
                decision.reason,
            )

            PipelineStateService.add_event(
                content=content,
                status="pipeline_decision",
                message=f"Next pipeline step: {decision.step}",
                metadata={
                    "step": decision.step,
                    "should_schedule_task": decision.should_schedule_task,
                    "reason": decision.reason,
                    "task_id": task_id,
                },
            )

            if not decision.should_schedule_task:
                if decision.step == PipelineStep.WAIT_AUDIO_APPROVAL:
                    PipelineStateService.mark_waiting_audio_approval(content)

                logger.info(
                    (
                        "Pipeline paused "
                        "task=continue_pipeline task_id=%s content_id=%s "
                        "step=%s reason=%s"
                    ),
                    task_id,
                    content_id,
                    decision.step,
                    decision.reason,
                )

                return {
                    "content_id": content_id,
                    "step": decision.step,
                    "paused": True,
                    "reason": decision.reason,
                }

            try:
                PipelineGenerationQuotaService.consume_for_step_once_or_raise(
                    content=content,
                    user=content.created_by,
                    step=decision.step,
                )
            except PipelineGenerationQuotaExceeded as exc:
                PipelineStateService.add_event(
                    content=content,
                    status="pipeline_quota_blocked",
                    message="Pipeline blocked because generation quota is exceeded.",
                    metadata={
                        "step": decision.step,
                        "reason": exc.result.reason,
                        "daily_limit": exc.result.daily_limit,
                        "used": exc.result.used,
                        "remaining": exc.result.remaining,
                        "task_id": task_id,
                    },
                )

                logger.info(
                    (
                        "Pipeline blocked by quota "
                        "task=continue_pipeline task_id=%s content_id=%s "
                        "step=%s reason=%s daily_limit=%s used=%s remaining=%s"
                    ),
                    task_id,
                    content_id,
                    decision.step,
                    exc.result.reason,
                    exc.result.daily_limit,
                    exc.result.used,
                    exc.result.remaining,
                )

                return {
                    "content_id": content_id,
                    "step": decision.step,
                    "scheduled": False,
                    "blocked": True,
                    "reason": exc.result.reason,
                    "daily_limit": exc.result.daily_limit,
                    "used": exc.result.used,
                    "remaining": exc.result.remaining,
                }

            PipelineStateService.set_current_step(
                content=content,
                step=decision.step,
                message=f"Scheduling pipeline step: {decision.step}",
                metadata={
                    "reason": decision.reason,
                    "task_id": task_id,
                },
            )

        scheduled = _schedule_pipeline_step(
            content_id=content_id,
            step=decision.step,
            task_id=task_id,
        )

        if not scheduled:
            content = Content.objects.get(id=content_id)

            PipelineStateService.add_event(
                content=content,
                status="pipeline_unknown_step",
                message=f"Unknown pipeline step: {decision.step}",
                metadata={
                    "step": decision.step,
                    "task_id": task_id,
                },
            )

            logger.warning(
                (
                    "Pipeline unknown step "
                    "task=continue_pipeline task_id=%s content_id=%s step=%s"
                ),
                task_id,
                content_id,
                decision.step,
            )

            return {
                "content_id": content_id,
                "step": decision.step,
                "scheduled": False,
                "reason": "Unknown step.",
            }

        logger.info(
            (
                "Pipeline step scheduled "
                "task=continue_pipeline task_id=%s content_id=%s step=%s"
            ),
            task_id,
            content_id,
            decision.step,
        )

        return {
            "content_id": content_id,
            "step": decision.step,
            "scheduled": True,
        }

    except Exception:
        logger.exception(
            "Pipeline orchestration failed task=continue_pipeline task_id=%s content_id=%s",
            task_id,
            content_id,
        )
        raise


def _schedule_pipeline_step(
    *,
    content_id: int,
    step: str,
    task_id: str | None = None,
) -> bool:
    """
    Schedule the concrete task for the selected pipeline step.

    Lazy imports prevent circular imports between pipeline orchestration and content tasks.
    """

    from apps.content import tasks as content_tasks

    step_task_map = {
        PipelineStep.GENERATE_DIALOGUE: content_tasks.generate_dialogue,
        PipelineStep.VALIDATE_SCRIPT_QUALITY: content_tasks.validate_script_quality,
        PipelineStep.GENERATE_TIMELINE: content_tasks.generate_timeline,
        PipelineStep.GENERATE_AUDIO: content_tasks.generate_audio,
        PipelineStep.GENERATE_SUBTITLE: content_tasks.generate_subtitle,
        PipelineStep.RENDER_VIDEO: content_tasks.render_video,
        PipelineStep.GENERATE_METADATA: content_tasks.generate_metadata,
        PipelineStep.FINALIZE: content_tasks.finalize_content,
    }

    task = step_task_map.get(step)

    if task is None:
        return False

    async_result = task.delay(content_id)

    logger.info(
        (
            "Concrete pipeline task dispatched "
            "orchestrator_task_id=%s content_id=%s step=%s dispatched_task_id=%s"
        ),
        task_id,
        content_id,
        step,
        async_result.id,
    )

    return True