from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanViewContent
from apps.content.models import Content
from apps.publishing.serializers import ContentYouTubePublicationSerializer
from apps.publishing.services.publication_service import YouTubePublicationService


class ContentYouTubePublicationAPIView(APIView):
    permission_classes = [CanViewContent]
    def get(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        publication = YouTubePublicationService.get_or_create_for_content(content)

        serializer = ContentYouTubePublicationSerializer(publication)

        return Response(
            {
                "content_id": content.id,
                "youtube_publication": serializer.data,
            },
            status=status.HTTP_200_OK,
        )