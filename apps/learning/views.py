from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanGenerateContent, CanViewContent
from apps.accounts.throttles import ReadRateThrottle, GenerationRateThrottle
from apps.content.models import Content
from apps.learning.models import ContentLearningData, ContentLearningPost
from apps.learning.serializers import (
    ContentLearningDataSerializer,
    ContentLearningPostSerializer,
    GenerateLearningPostsSerializer,
    LearningPostStatusUpdateSerializer,
)
from apps.learning.services.learning_post_generator import LearningPostGenerator


class ContentLearningDataAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]
    def get(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        learning_data, _ = ContentLearningData.objects.get_or_create(
            content=content,
            defaults={
                "vocabulary": getattr(content, "vocabulary", []) or [],
                "grammar_notes": getattr(content, "grammar_notes", []) or [],
                "useful_expressions": getattr(content, "useful_expressions", []) or [],
            },
        )

        serializer = ContentLearningDataSerializer(learning_data)
        return Response(serializer.data, status=status.HTTP_200_OK)


class ContentLearningPostsGenerateAPIView(APIView):
    permission_classes = [CanGenerateContent]
    throttle_classes = [GenerationRateThrottle]
    def post(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        serializer = GenerateLearningPostsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        generator = LearningPostGenerator()
        posts = generator.generate_for_content(
            content=content,
            language_code=serializer.validated_data["language_code"],
            regenerate=serializer.validated_data["regenerate"],
        )

        output_serializer = ContentLearningPostSerializer(posts, many=True)

        return Response(
            {
                "content_id": content.id,
                "count": len(posts),
                "posts": output_serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


class ContentLearningPostsAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]
    def get(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        posts = (
            ContentLearningPost.objects.filter(content=content)
            .exclude(status=ContentLearningPost.Status.ARCHIVED)
            .order_by("-created_at")
        )

        serializer = ContentLearningPostSerializer(posts, many=True)

        return Response(
            {
                "content_id": content.id,
                "count": posts.count(),
                "posts": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class ContentLearningPostDetailAPIView(APIView):
    permission_classes = [CanViewContent, CanGenerateContent]
    throttle_classes = [ReadRateThrottle]
    def get(self, request, content_id, learning_post_id):
        post = get_object_or_404(
            ContentLearningPost,
            id=learning_post_id,
            content_id=content_id,
        )

        serializer = ContentLearningPostSerializer(post)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request, content_id, learning_post_id):
        post = get_object_or_404(
            ContentLearningPost,
            id=learning_post_id,
            content_id=content_id,
        )

        serializer = LearningPostStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        post.status = serializer.validated_data["status"]
        post.save(update_fields=["status", "updated_at"])

        output_serializer = ContentLearningPostSerializer(post)
        return Response(output_serializer.data, status=status.HTTP_200_OK)