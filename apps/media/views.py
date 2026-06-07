from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanViewContent
from apps.accounts.throttles import GenerationRateThrottle
from apps.content.models import Content
from apps.media.serializers import ContentMediaAssetSerializer
from apps.media.services.media_asset_service import MediaAssetService


class ContentMediaAssetAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [GenerationRateThrottle]
    def get(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        media_asset = MediaAssetService.get_or_create_for_content(content)

        serializer = ContentMediaAssetSerializer(media_asset)

        return Response(
            {
                "content_id": content.id,
                "media_asset": serializer.data,
            },
            status=status.HTTP_200_OK,
        )