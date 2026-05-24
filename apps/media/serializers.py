from rest_framework import serializers

from apps.media.models import ContentMediaAsset


class ContentMediaAssetSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentMediaAsset
        fields = [
            "id",
            "content",
            "audio_path",
            "subtitle_path",
            "video_path",
            "thumbnail_path",
            "duration_seconds",
            "extra",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "content",
            "created_at",
            "updated_at",
        ]