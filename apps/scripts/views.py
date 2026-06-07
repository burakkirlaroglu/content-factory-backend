from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanGenerateContent, CanViewContent
from apps.accounts.throttles import ReadRateThrottle
from apps.content.models import Content
from apps.scripts.models import ContentEpisodePlan, ContentSection
from apps.scripts.serializers import (
    ContentEpisodePlanSerializer,
    ContentScriptSerializer,
    ContentSectionSerializer,
)
from apps.scripts.services.script_data_service import ScriptDataService


class ContentScriptAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]
    def get(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        script = ScriptDataService.get_or_create_for_content(content)

        serializer = ContentScriptSerializer(script)

        return Response(
            {
                "content_id": content.id,
                "script": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class ContentEpisodePlanAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]
    def get(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        try:
            plan = content.episode_plan
        except ContentEpisodePlan.DoesNotExist:
            return Response(
                {
                    "content_id": content.id,
                    "detail": "Episode plan not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ContentEpisodePlanSerializer(plan)

        return Response(
            {
                "content_id": content.id,
                "plan": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class ContentSectionsAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]
    def get(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        sections = ContentSection.objects.filter(
            content=content,
        ).order_by("index")

        serializer = ContentSectionSerializer(sections, many=True)

        return Response(
            {
                "content_id": content.id,
                "count": sections.count(),
                "sections": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class ContentSectionDetailAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]
    def get(self, request, content_id, section_id):
        section = get_object_or_404(
            ContentSection,
            id=section_id,
            content_id=content_id,
        )

        serializer = ContentSectionSerializer(section)

        return Response(serializer.data, status=status.HTTP_200_OK)