from apps.accounts.permissions import CanViewContent, CanGenerateContent
from apps.accounts.throttles import ReadRateThrottle, PipelineActionRateThrottle
from apps.pipelines.models import ContentPipelineEvent
from apps.pipelines.serializers import ContentPipelineEventSerializer
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.content.models import Content
from apps.pipelines.serializers import ContentPipelineStateSerializer
from apps.pipelines.services.pipeline_state_service import PipelineStateService
from apps.pipelines.tasks import continue_pipeline


class ContentPipelineEventsAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]
    def get(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        events = (
            ContentPipelineEvent.objects
            .filter(content=content)
            .select_related("section")
            .order_by("created_at")
        )

        serializer = ContentPipelineEventSerializer(events, many=True)

        return Response(
            {
                "content_id": content.id,
                "count": events.count(),
                "events": serializer.data,
            },
            status=status.HTTP_200_OK,
        )



class ContentPipelineStateAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]
    def get(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        state = PipelineStateService.get_or_create_for_content(content)

        serializer = ContentPipelineStateSerializer(state)

        return Response(
            {
                "content_id": content.id,
                "pipeline_state": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class ContentPipelineResumeAPIView(APIView):
    permission_classes = [CanGenerateContent]
    throttle_classes = [PipelineActionRateThrottle]
    def post(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        PipelineStateService.mark_resume_requested(content)

        task = continue_pipeline.delay(content.id)

        return Response(
            {
                "content_id": content.id,
                "task_id": task.id,
                "detail": "Pipeline resume requested.",
            },
            status=status.HTTP_202_ACCEPTED,
        )


class ContentPipelineApproveAudioAPIView(APIView):
    permission_classes = [CanGenerateContent]
    throttle_classes = [PipelineActionRateThrottle]
    def post(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        approved_by = request.data.get("approved_by") or "ui"

        state = PipelineStateService.approve_audio(
            content=content,
            approved_by=approved_by,
        )

        task = continue_pipeline.delay(content.id)

        serializer = ContentPipelineStateSerializer(state)

        return Response(
            {
                "content_id": content.id,
                "task_id": task.id,
                "pipeline_state": serializer.data,
                "detail": "Audio generation approved.",
            },
            status=status.HTTP_202_ACCEPTED,
        )


class ContentPipelineApproveQualityOverrideAPIView(APIView):
    permission_classes = [CanGenerateContent]
    throttle_classes = [PipelineActionRateThrottle]
    def post(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        state = PipelineStateService.approve_quality_override(content)

        task = continue_pipeline.delay(content.id)

        serializer = ContentPipelineStateSerializer(state)

        return Response(
            {
                "content_id": content.id,
                "task_id": task.id,
                "pipeline_state": serializer.data,
                "detail": "Script quality override approved.",
            },
            status=status.HTTP_202_ACCEPTED,
        )