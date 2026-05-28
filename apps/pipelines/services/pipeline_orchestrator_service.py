# apps/pipelines/services/pipeline_orchestrator_service.py

from __future__ import annotations

from dataclasses import dataclass

from apps.content.constants import ContentStatus, PipelineStep
from apps.content.models import Content
from apps.media.services.media_asset_service import MediaAssetService
from apps.pipelines.services.pipeline_state_service import PipelineStateService
from apps.publishing.services.publication_service import YouTubePublicationService
from apps.scripts.services.script_data_service import ScriptDataService


@dataclass(frozen=True)
class PipelineDecision:
    step: str
    should_schedule_task: bool = True
    reason: str = ""


class PipelineOrchestratorService:
    @classmethod
    def decide_next_step(cls, content: Content) -> PipelineDecision:
        state = PipelineStateService.get_or_create_for_content(content)
        script = ScriptDataService.get_payload_for_content(content)
        media = MediaAssetService.get_payload_for_content(content)
        publication = YouTubePublicationService.get_payload_for_content(content)

        if content.status == ContentStatus.DONE:
            return PipelineDecision(
                step=PipelineStep.COMPLETE,
                should_schedule_task=False,
                reason="Content is already done.",
            )

        if content.status == ContentStatus.UPLOADED:
            return PipelineDecision(
                step=PipelineStep.COMPLETE,
                should_schedule_task=False,
                reason="Content is already uploaded.",
            )

        if not script["dialogue"]:
            return PipelineDecision(
                step=PipelineStep.GENERATE_DIALOGUE,
                reason="Dialogue is missing.",
            )

        if not state.script_quality_passed:
            if content.status == ContentStatus.WAITING_SCRIPT_REVIEW:
                return PipelineDecision(
                    step=PipelineStep.WAIT_SCRIPT_REVIEW,
                    should_schedule_task=False,
                    reason="Script quality failed and waits for manual review.",
                )

            return PipelineDecision(
                step=PipelineStep.VALIDATE_SCRIPT_QUALITY,
                reason="Script quality has not passed yet.",
            )

        if not script["timeline"]:
            return PipelineDecision(
                step=PipelineStep.GENERATE_TIMELINE,
                reason="Timeline is missing.",
            )

        if not state.audio_approved:
            return PipelineDecision(
                step=PipelineStep.WAIT_AUDIO_APPROVAL,
                should_schedule_task=False,
                reason="Audio generation requires manual approval.",
            )

        if not media["audio_path"]:
            return PipelineDecision(
                step=PipelineStep.GENERATE_AUDIO,
                reason="Audio is missing.",
            )

        if not media["subtitle_path"]:
            return PipelineDecision(
                step=PipelineStep.GENERATE_SUBTITLE,
                reason="Subtitle is missing.",
            )

        if not media["video_path"]:
            return PipelineDecision(
                step=PipelineStep.RENDER_VIDEO,
                reason="Video is missing.",
            )

        if not publication["title"] or not publication["description"]:
            return PipelineDecision(
                step=PipelineStep.GENERATE_METADATA,
                reason="Publishing metadata is missing.",
            )

        if content.status != ContentStatus.DONE:
            return PipelineDecision(
                step=PipelineStep.FINALIZE,
                reason="All required generated media objects exist. Content should be finalized.",
            )

        return PipelineDecision(
            step=PipelineStep.COMPLETE,
            should_schedule_task=False,
            reason="Pipeline is complete.",
        )