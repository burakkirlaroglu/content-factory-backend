from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanViewContent
from apps.accounts.throttles import ReadRateThrottle
from apps.content.models import Content
from apps.publishing.serializers import ContentExportMetadataSerializer
from apps.publishing.services.export_metadata_service import ExportMetadataService


class ContentExportMetadataAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]

    def get(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        metadata = ExportMetadataService.get_or_create_for_content(content)

        serializer = ContentExportMetadataSerializer(metadata)

        return Response(
            {
                "content_id": content.id,
                "export_metadata": serializer.data,
            },
            status=status.HTTP_200_OK,
        )