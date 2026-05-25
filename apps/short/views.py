from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanViewContent, CanGenerateContent
from apps.accounts.throttles import ReadRateThrottle, GenerationRateThrottle
from apps.content.models import Content
from apps.short.models import ContentShort
from apps.short.serializers import (
    ContentShortSerializer,
    GenerateMockShortSerializer,
)
from apps.short.services.short_source_service import ShortSourceService
from apps.short.tasks import create_mock_short_for_content


class ContentShortsAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]
    def get(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        shorts = ContentShort.objects.filter(
            content=content,
        ).order_by("-created_at")

        serializer = ContentShortSerializer(shorts, many=True)

        return Response(
            {
                "content_id": content.id,
                "count": shorts.count(),
                "shorts": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class ContentShortSourcesAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]
    def get(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        sources = ShortSourceService.list_sources(content)

        return Response(
            {
                "content_id": content.id,
                "sources": sources,
            },
            status=status.HTTP_200_OK,
        )


class ContentMockShortGenerateAPIView(APIView):
    permission_classes = [CanGenerateContent]
    throttle_classes = [GenerationRateThrottle]
    def post(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        serializer = GenerateMockShortSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        source_type = serializer.validated_data.get("source_type", "") or ""
        source_index = serializer.validated_data.get("source_index", None)

        try:
            short, task = create_mock_short_for_content(
                content_id=content.id,
                short_type=serializer.validated_data["short_type"],
                language_code=serializer.validated_data["language_code"],
                duration_seconds=serializer.validated_data["duration_seconds"],
                source_type=source_type,
                source_index=source_index,
            )
        except ValueError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        output_serializer = ContentShortSerializer(short)

        return Response(
            {
                "content_id": content.id,
                "short_id": short.id,
                "task_id": task.id,
                "short": output_serializer.data,
                "message": "Mock short generation started.",
            },
            status=status.HTTP_202_ACCEPTED,
        )


class ContentShortDetailAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]
    def get(self, request, content_id, short_id):
        short = get_object_or_404(
            ContentShort,
            id=short_id,
            content_id=content_id,
        )

        serializer = ContentShortSerializer(short)
        return Response(serializer.data, status=status.HTTP_200_OK)