from apps.content.models import Content
from apps.pipelines.models import ContentPipelineEvent
from apps.pipelines.services.pipeline_event_service import PipelineEventService


class ContentStatusService:
    @staticmethod
    def set_status(content_id: int, status: str, message: str | None = None):
        Content.objects.filter(id=content_id).update(status=status)

        PipelineEventService.create(
            content_id=content_id,
            status=status,
            message=message,
        )

    @staticmethod
    def set_failed(content_id: int, message: str):
        Content.objects.filter(id=content_id).update(
            status="failed",
            error_message=message,
        )

        PipelineEventService.create(
            content_id=content_id,
            status="failed",
            message=message,
        )