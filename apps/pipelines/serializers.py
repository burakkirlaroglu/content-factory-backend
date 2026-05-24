from rest_framework import serializers

from apps.pipelines.models import ContentPipelineEvent, ContentPipelineState


class ContentPipelineEventSerializer(serializers.ModelSerializer):
    section_index = serializers.SerializerMethodField()

    class Meta:
        model = ContentPipelineEvent
        fields = [
            "id",
            "content",
            "section",
            "section_index",
            "status",
            "message",
            "metadata",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "content",
            "section",
            "section_index",
            "status",
            "message",
            "metadata",
            "created_at",
        ]

    def get_section_index(self, obj):
        if obj.section_id and obj.section:
            return obj.section.index

        return None



class ContentPipelineStateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentPipelineState
        fields = [
            "id",
            "content",
            "current_step",
            "last_completed_step",
            "script_quality_passed",
            "script_quality_checked_at",
            "script_regeneration_attempts",
            "max_script_regeneration_attempts",
            "quality_override_approved",
            "quality_override_approved_at",
            "audio_approved",
            "audio_approved_at",
            "audio_approved_by",
            "resume_requested_at",
            "last_error",
            "extra",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields