# apps/pipelines/tasks.py

import logging

from django.db import transaction

from apps.content.constants import PipelineStep
from apps.content.models import Content
from apps.pipelines.models import ContentPipelineState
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

    Bu task ağır iş yapmaz.
    Sadece mevcut DB state'e bakar ve sıradaki step task'ını tetikler.
    """

    content = Content.objects.get(id=content_id)

    with transaction.atomic():
        # Aynı content için iki orchestrator aynı anda karar vermesin.
        ContentPipelineState.objects.select_for_update().get_or_create(
            content=content,
        )

        decision = PipelineOrchestratorService.decide_next_step(content)

        PipelineStateService.add_event(
            content=content,
            status="pipeline_decision",
            message=f"Next pipeline step: {decision.step}",
            metadata={
                "step": decision.step,
                "should_schedule_task": decision.should_schedule_task,
                "reason": decision.reason,
            },
        )

        if not decision.should_schedule_task:
            if decision.step == PipelineStep.WAIT_AUDIO_APPROVAL:
                PipelineStateService.mark_waiting_audio_approval(content)

            logger.info(
                "Pipeline paused content_id=%s step=%s reason=%s",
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

        PipelineStateService.set_current_step(
            content=content,
            step=decision.step,
            message=f"Scheduling pipeline step: {decision.step}",
            metadata={
                "reason": decision.reason,
            },
        )

    # Lazy import: circular import engellemek için.
    from apps.content import tasks as content_tasks

    if decision.step == PipelineStep.GENERATE_DIALOGUE:
        content_tasks.generate_dialogue.delay(content_id)

    elif decision.step == PipelineStep.VALIDATE_SCRIPT_QUALITY:
        content_tasks.validate_script_quality.delay(content_id)

    elif decision.step == PipelineStep.GENERATE_TIMELINE:
        content_tasks.generate_timeline.delay(content_id)

    elif decision.step == PipelineStep.GENERATE_AUDIO:
        content_tasks.generate_audio.delay(content_id)

    elif decision.step == PipelineStep.GENERATE_SUBTITLE:
        content_tasks.generate_subtitle.delay(content_id)

    elif decision.step == PipelineStep.RENDER_VIDEO:
        content_tasks.render_video.delay(content_id)

    elif decision.step == PipelineStep.GENERATE_METADATA:
        content_tasks.generate_metadata.delay(content_id)

    elif decision.step == PipelineStep.FINALIZE:
        content_tasks.finalize_content.delay(content_id)

    else:
        PipelineStateService.add_event(
            content=content,
            status="pipeline_unknown_step",
            message=f"Unknown pipeline step: {decision.step}",
        )

        return {
            "content_id": content_id,
            "step": decision.step,
            "scheduled": False,
            "reason": "Unknown step.",
        }

    return {
        "content_id": content_id,
        "step": decision.step,
        "scheduled": True,
    }