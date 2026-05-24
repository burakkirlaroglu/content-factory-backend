from rest_framework import serializers

from apps.learning.models import ContentLearningData, ContentLearningPost


class ContentLearningDataSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentLearningData
        fields = [
            "id",
            "content",
            "vocabulary",
            "grammar_notes",
            "useful_expressions",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "content",
            "created_at",
            "updated_at",
        ]


class ContentLearningPostSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentLearningPost
        fields = [
            "id",
            "content",
            "post_type",
            "language_code",
            "title",
            "body",
            "source_key",
            "status",
            "extra",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "content",
            "source_key",
            "extra",
            "created_at",
            "updated_at",
        ]


class GenerateLearningPostsSerializer(serializers.Serializer):
    language_code = serializers.CharField(
        required=False,
        default="en",
        max_length=10,
    )

    regenerate = serializers.BooleanField(
        required=False,
        default=False,
    )


class LearningPostStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=ContentLearningPost.Status.choices,
    )