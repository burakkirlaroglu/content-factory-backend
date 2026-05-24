from rest_framework import serializers

from apps.scripts.models import ContentEpisodePlan, ContentSection, ContentScript


class ContentScriptSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentScript
        fields = [
            "id",
            "content",
            "scene",
            "dialogue",
            "timeline",
            "manual_conversation_payload",
            "source_type",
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


class ContentEpisodePlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentEpisodePlan
        fields = [
            "id",
            "content",
            "scene",
            "episode_goal",
            "target_word_count",
            "target_section_count",
            "raw_plan",
            "status",
            "error_message",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "content",
            "created_at",
            "updated_at",
        ]


class ContentSectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentSection
        fields = [
            "id",
            "content",
            "plan",
            "index",
            "name",
            "goal",
            "conversation_progression",
            "concrete_progress",
            "transition_from_previous",
            "target_words",
            "target_turns",
            "new_information",
            "must_include_naturally",
            "avoid_repeating",
            "rules",
            "dialogue",
            "word_count",
            "turn_count",
            "review",
            "review_score",
            "review_passes",
            "status",
            "generation_attempts",
            "rewrite_attempts",
            "error_message",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "content",
            "plan",
            "created_at",
            "updated_at",
        ]
