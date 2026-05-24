from rest_framework import serializers

from apps.publishing.models import ContentYouTubePublication


class ContentYouTubePublicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentYouTubePublication
        fields = [
            "id",
            "content",
            "title",
            "description",
            "tags",
            "video_id",
            "url",
            "status",
            "error_message",
            "uploaded_at",
            "extra",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "content",
            "video_id",
            "url",
            "status",
            "error_message",
            "uploaded_at",
            "extra",
            "created_at",
            "updated_at",
        ]