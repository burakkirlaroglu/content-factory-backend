# apps/content/services/content_creation_service.py

from dataclasses import dataclass
from typing import Any

from django.contrib.auth import get_user_model

from apps.content.models import Content
from apps.content.tasks import run_content_pipeline
from apps.pipelines.services.pipeline_event_service import PipelineEventService
from apps.scripts.services.dialogue_service import DialogueService


User = get_user_model()


@dataclass
class ContentCreationResult:
    content: Content
    task_id: str | None = None
    script_result: dict[str, Any] | None = None


class ContentCreationService:
    @classmethod
    def create(
        cls,
        serializer,
        *,
        user: User | None = None,
    ) -> ContentCreationResult:
        start_pipeline = serializer.validated_data.get("start_pipeline", True)
        script_only = serializer.validated_data.get("script_only", False)
        pipeline_type = serializer.validated_data.get("pipeline_type", "full_auto")

        save_kwargs = {}

        if user and user.is_authenticated:
            save_kwargs["created_by"] = user

        content = serializer.save(**save_kwargs)

        task_id = None
        script_result = None

        if pipeline_type == "manual_conversation":
            cls._mark_waiting_manual_conversation(content)

        elif start_pipeline:
            task = run_content_pipeline(content.id)
            task_id = task.id

        elif script_only:
            script_result = DialogueService.generate(content)

        content.refresh_from_db()

        return ContentCreationResult(
            content=content,
            task_id=task_id,
            script_result=script_result,
        )

    @staticmethod
    def _mark_waiting_manual_conversation(content: Content) -> None:
        content.status = "waiting_manual_conversation"
        content.save(update_fields=["status", "updated_at"])

        PipelineEventService.create(
            content_id=content.id,
            status="waiting_manual_conversation",
            message="Content created. Waiting for manual conversation.",
        )