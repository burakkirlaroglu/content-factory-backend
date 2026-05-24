# apps/pipelines/services/pipeline_state_service.py

from __future__ import annotations

from django.utils import timezone

from apps.content.constants import ContentStatus, PipelineStep
from apps.content.models import Content
from apps.pipelines.models import ContentPipelineEvent, ContentPipelineState


class PipelineStateService:
    @classmethod
    def get_or_create_for_content(
        cls,
        content: Content,
    ) -> ContentPipelineState:
        state, _ = ContentPipelineState.objects.get_or_create(
            content=content,
        )

        return state

    @classmethod
    def add_event(
        cls,
        content: Content,
        status: str,
        message: str | None = None,
        metadata: dict | None = None,
    ) -> ContentPipelineEvent:
        return ContentPipelineEvent.objects.create(
            content=content,
            status=status,
            message=message,
            metadata=metadata or {},
        )

    @classmethod
    def set_current_step(
        cls,
        content: Content,
        step: str,
        status: str | None = None,
        message: str | None = None,
        metadata: dict | None = None,
    ) -> ContentPipelineState:
        state = cls.get_or_create_for_content(content)

        state.current_step = step
        state.last_error = None
        state.save(
            update_fields=[
                "current_step",
                "last_error",
                "updated_at",
            ]
        )

        if status:
            content.status = status
            content.error_message = None
            content.save(
                update_fields=[
                    "status",
                    "error_message",
                    "updated_at",
                ]
            )

        if message or status:
            cls.add_event(
                content=content,
                status=status or step,
                message=message,
                metadata={
                    "current_step": step,
                    **(metadata or {}),
                },
            )

        return state

    @classmethod
    def mark_completed(
        cls,
        content: Content,
        step: str,
        status: str,
        message: str | None = None,
        metadata: dict | None = None,
    ) -> ContentPipelineState:
        state = cls.get_or_create_for_content(content)

        state.last_completed_step = step
        state.current_step = None
        state.last_error = None
        state.save(
            update_fields=[
                "last_completed_step",
                "current_step",
                "last_error",
                "updated_at",
            ]
        )

        content.status = status
        content.error_message = None
        content.save(
            update_fields=[
                "status",
                "error_message",
                "updated_at",
            ]
        )

        cls.add_event(
            content=content,
            status=status,
            message=message,
            metadata={
                "completed_step": step,
                **(metadata or {}),
            },
        )

        return state

    @classmethod
    def mark_failed(
        cls,
        content: Content,
        step: str,
        error_message: str,
        public_status: str = ContentStatus.FAILED,
    ) -> ContentPipelineState:
        state = cls.get_or_create_for_content(content)

        state.current_step = step
        state.last_error = error_message
        state.save(
            update_fields=[
                "current_step",
                "last_error",
                "updated_at",
            ]
        )

        content.status = public_status
        content.error_message = error_message
        content.save(
            update_fields=[
                "status",
                "error_message",
                "updated_at",
            ]
        )

        cls.add_event(
            content=content,
            status=public_status,
            message=error_message,
            metadata={
                "failed_step": step,
            },
        )

        return state

    @classmethod
    def mark_script_quality_passed(
        cls,
        content: Content,
        metadata: dict | None = None,
    ) -> ContentPipelineState:
        state = cls.get_or_create_for_content(content)

        state.script_quality_passed = True
        state.script_quality_checked_at = timezone.now()
        state.last_error = None
        state.save(
            update_fields=[
                "script_quality_passed",
                "script_quality_checked_at",
                "last_error",
                "updated_at",
            ]
        )

        return cls.mark_completed(
            content=content,
            step=PipelineStep.VALIDATE_SCRIPT_QUALITY,
            status=ContentStatus.SCRIPT_QUALITY_PASSED,
            message="Script quality passed.",
            metadata=metadata,
        )

    @classmethod
    def mark_script_quality_failed(
        cls,
        content: Content,
        report: dict,
    ) -> ContentPipelineState:
        state = cls.get_or_create_for_content(content)

        state.script_quality_passed = False
        state.script_quality_checked_at = timezone.now()
        state.last_error = "Script quality failed."
        state.save(
            update_fields=[
                "script_quality_passed",
                "script_quality_checked_at",
                "last_error",
                "updated_at",
            ]
        )

        content.status = ContentStatus.WAITING_SCRIPT_REVIEW
        content.error_message = "Script quality failed. Waiting for manual review."
        content.save(
            update_fields=[
                "status",
                "error_message",
                "updated_at",
            ]
        )

        cls.add_event(
            content=content,
            status=ContentStatus.WAITING_SCRIPT_REVIEW,
            message="Script quality failed. Waiting for manual review.",
            metadata=report,
        )

        return state

    @classmethod
    def approve_quality_override(
        cls,
        content: Content,
    ) -> ContentPipelineState:
        state = cls.get_or_create_for_content(content)

        state.quality_override_approved = True
        state.quality_override_approved_at = timezone.now()
        state.script_quality_passed = True
        state.last_error = None
        state.save(
            update_fields=[
                "quality_override_approved",
                "quality_override_approved_at",
                "script_quality_passed",
                "last_error",
                "updated_at",
            ]
        )

        content.status = ContentStatus.SCRIPT_QUALITY_BYPASSED
        content.error_message = None
        content.save(
            update_fields=[
                "status",
                "error_message",
                "updated_at",
            ]
        )

        cls.add_event(
            content=content,
            status=ContentStatus.SCRIPT_QUALITY_BYPASSED,
            message="Script quality was manually approved/bypassed.",
        )

        return state

    @classmethod
    def mark_waiting_audio_approval(
        cls,
        content: Content,
    ) -> ContentPipelineState:
        state = cls.get_or_create_for_content(content)

        state.current_step = PipelineStep.WAIT_AUDIO_APPROVAL
        state.save(
            update_fields=[
                "current_step",
                "updated_at",
            ]
        )

        content.status = ContentStatus.WAITING_AUDIO_APPROVAL
        content.error_message = None
        content.save(
            update_fields=[
                "status",
                "error_message",
                "updated_at",
            ]
        )

        cls.add_event(
            content=content,
            status=ContentStatus.WAITING_AUDIO_APPROVAL,
            message="Pipeline is waiting for audio/TTS approval.",
            metadata={
                "reason": "TTS is a paid external side effect.",
            },
        )

        return state

    @classmethod
    def approve_audio(
        cls,
        content: Content,
        approved_by: str | None = None,
    ) -> ContentPipelineState:
        state = cls.get_or_create_for_content(content)

        state.audio_approved = True
        state.audio_approved_at = timezone.now()
        state.audio_approved_by = approved_by
        state.last_error = None
        state.save(
            update_fields=[
                "audio_approved",
                "audio_approved_at",
                "audio_approved_by",
                "last_error",
                "updated_at",
            ]
        )

        content.status = ContentStatus.AUDIO_APPROVED
        content.error_message = None
        content.save(
            update_fields=[
                "status",
                "error_message",
                "updated_at",
            ]
        )

        cls.add_event(
            content=content,
            status=ContentStatus.AUDIO_APPROVED,
            message="Audio generation was approved.",
            metadata={
                "approved_by": approved_by,
            },
        )

        return state

    @classmethod
    def mark_resume_requested(
        cls,
        content: Content,
    ) -> ContentPipelineState:
        state = cls.get_or_create_for_content(content)

        state.resume_requested_at = timezone.now()
        state.last_error = None
        state.save(
            update_fields=[
                "resume_requested_at",
                "last_error",
                "updated_at",
            ]
        )

        cls.add_event(
            content=content,
            status="pipeline_resume_requested",
            message="Pipeline resume was requested.",
        )

        return state