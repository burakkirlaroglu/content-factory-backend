from rest_framework import serializers

from apps.publishing.models import ContentExportMetadata


class ContentExportMetadataSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentExportMetadata
        fields = [
            "id",
            "content",
            "title",
            "description",
            "tags",
            "status",
            "error_message",
            "extra",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "content",
            "status",
            "error_message",
            "extra",
            "created_at",
            "updated_at",
        ]