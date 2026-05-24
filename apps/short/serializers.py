from rest_framework import serializers

from apps.short.models import ContentShort


class ContentShortSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentShort
        fields = [
            "id",
            "content",
            "short_type",
            "language_code",
            "title",
            "script",
            "segments",
            "duration_seconds",
            "source_type",
            "source_index",
            "source_payload",
            "audio_path",
            "video_path",
            "status",
            "error_message",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "content",
            "script",
            "segments",
            "source_payload",
            "audio_path",
            "video_path",
            "status",
            "error_message",
            "created_at",
            "updated_at",
        ]


class GenerateMockShortSerializer(serializers.Serializer):
    short_type = serializers.ChoiceField(
        choices=ContentShort.ShortType.choices,
        required=False,
        default=ContentShort.ShortType.DAILY_EXPRESSION,
    )
    language_code = serializers.CharField(
        required=False,
        default="en",
        max_length=10,
    )
    duration_seconds = serializers.IntegerField(
        required=False,
        default=20,
        min_value=10,
        max_value=60,
    )
    source_type = serializers.ChoiceField(
        choices=ContentShort.SourceType.choices,
        required=False,
        allow_blank=True,
    )
    source_index = serializers.IntegerField(
        required=False,
        min_value=0,
    )

    def validate(self, attrs):
        source_type = attrs.get("source_type")
        source_index = attrs.get("source_index")

        if source_type and source_index is None:
            raise serializers.ValidationError(
                {
                    "source_index": "source_index is required when source_type is provided."
                }
            )

        if source_index is not None and not source_type:
            raise serializers.ValidationError(
                {
                    "source_type": "source_type is required when source_index is provided."
                }
            )

        return attrs