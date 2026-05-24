from apps.pipelines.models import ContentPipelineEvent


class PipelineEventService:
    @staticmethod
    def create(content_id, status, message=None, section=None, metadata=None):
        return ContentPipelineEvent.objects.create(
            content_id=content_id,
            section=section,
            status=status,
            message=message,
            metadata=metadata or {},
        )