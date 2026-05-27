# apps/content/serializers.py

from rest_framework import serializers

from apps.content.models import Content
from apps.learning.services.learning_data_service import LearningDataService
from apps.media.services.media_asset_service import MediaAssetService
from apps.pipelines.serializers import ContentPipelineEventSerializer
from apps.publishing.services.publication_service import YouTubePublicationService
from apps.scripts.serializers import (
    ContentEpisodePlanSerializer,
    ContentSectionSerializer,
)
from apps.scripts.services.prompt_engine import PromptEngine
from apps.scripts.services.script_data_service import ScriptDataService


class ContentCreatedBySerializer(serializers.Serializer):
    id = serializers.IntegerField()
    username = serializers.CharField()
    email = serializers.EmailField(allow_blank=True)


class ContentCreateSerializer(serializers.ModelSerializer):
    start_pipeline = serializers.BooleanField(
        write_only=True,
        required=False,
        default=True,
    )
    script_only = serializers.BooleanField(
        write_only=True,
        required=False,
        default=False,
    )

    class Meta:
        model = Content
        fields = [
            "title",
            "topic",
            "language",
            "level",
            "duration_minutes",
            "target_word_count",
            "pipeline_type",
            "start_pipeline",
            "script_only",
        ]

    def validate_duration_minutes(self, value):
        if value < 1:
            raise serializers.ValidationError("duration_minutes must be at least 1.")

        if value > 60:
            raise serializers.ValidationError("duration_minutes must be at most 60.")

        return value

    def validate(self, attrs):
        start_pipeline = attrs.get("start_pipeline", True)
        script_only = attrs.get("script_only", False)
        pipeline_type = attrs.get("pipeline_type", "full_auto")

        if start_pipeline and script_only:
            raise serializers.ValidationError(
                "start_pipeline and script_only cannot both be true."
            )

        if pipeline_type == "manual_conversation" and script_only:
            raise serializers.ValidationError(
                "script_only cannot be true when pipeline_type is manual_conversation."
            )

        return attrs

    def create(self, validated_data):
        validated_data.pop("start_pipeline", None)
        validated_data.pop("script_only", None)

        if not validated_data.get("target_word_count"):
            validated_data["target_word_count"] = (
                PromptEngine.calculate_target_word_count(
                    duration_minutes=validated_data.get("duration_minutes", 8),
                    level=validated_data.get("level", "A2"),
                )
            )

        return super().create(validated_data)


class ManualConversationSubmitSerializer(serializers.Serializer):
    scene = serializers.CharField()
    dialogue = serializers.ListField()
    vocabulary = serializers.ListField(required=False, default=list)
    grammar_notes = serializers.ListField(required=False, default=list)
    useful_expressions = serializers.ListField(required=False, default=list)


class ContentArtifactSerializerMixin:
    """
    Content üzerindeki legacy artifact alanlarını doğrudan okumamak için
    serializer seviyesinde domain service-backed accessor sağlar.

    Bu sayede API response backward compatible kalabilir; fakat source of truth
    Content modelindeki legacy alanlar değil, ilgili domain modelleri olur.
    """

    def _get_script_payload(self, obj):
        if not hasattr(obj, "_script_payload_cache"):
            obj._script_payload_cache = ScriptDataService.get_payload_for_content(obj)

        return obj._script_payload_cache

    def _get_learning_payload(self, obj):
        if not hasattr(obj, "_learning_payload_cache"):
            obj._learning_payload_cache = LearningDataService.get_payload_for_content(
                obj
            )

        return obj._learning_payload_cache

    def _get_media_payload(self, obj):
        if not hasattr(obj, "_media_payload_cache"):
            obj._media_payload_cache = MediaAssetService.get_payload_for_content(obj)

        return obj._media_payload_cache

    def _get_publication_payload(self, obj):
        if not hasattr(obj, "_publication_payload_cache"):
            obj._publication_payload_cache = (
                YouTubePublicationService.get_payload_for_content(obj)
            )

        return obj._publication_payload_cache

    def _get_dialogue_word_count(self, obj):
        script_payload = self._get_script_payload(obj)
        dialogue = script_payload.get("dialogue") or []

        return sum(
            len((item.get("text") or "").split())
            for item in dialogue
            if isinstance(item, dict)
        )

    def _get_dialogue_item_count(self, obj):
        script_payload = self._get_script_payload(obj)
        dialogue = script_payload.get("dialogue") or []

        return len(dialogue)

    def _get_created_by(self, obj):
        user = getattr(obj, "created_by", None)

        if not user:
            return None

        return {
            "id": user.id,
            "username": user.username,
            "email": user.email or "",
        }


class ContentDetailSerializer(
    ContentArtifactSerializerMixin,
    serializers.ModelSerializer,
):
    created_by = serializers.SerializerMethodField()

    scene = serializers.SerializerMethodField()
    dialogue = serializers.SerializerMethodField()
    dialogue_word_count = serializers.SerializerMethodField()
    dialogue_item_count = serializers.SerializerMethodField()
    estimated_minutes = serializers.SerializerMethodField()
    timeline = serializers.SerializerMethodField()
    manual_conversation_payload = serializers.SerializerMethodField()

    vocabulary = serializers.SerializerMethodField()
    grammar_notes = serializers.SerializerMethodField()
    useful_expressions = serializers.SerializerMethodField()

    audio_path = serializers.SerializerMethodField()
    subtitle_path = serializers.SerializerMethodField()
    video_path = serializers.SerializerMethodField()

    youtube_title = serializers.SerializerMethodField()
    youtube_description = serializers.SerializerMethodField()
    youtube_tags = serializers.SerializerMethodField()
    youtube_video_id = serializers.SerializerMethodField()

    episode_plan = ContentEpisodePlanSerializer(read_only=True)
    sections = ContentSectionSerializer(many=True, read_only=True)
    pipeline_events = ContentPipelineEventSerializer(many=True, read_only=True)

    class Meta:
        model = Content
        fields = [
            "id",
            "title",
            "topic",
            "language",
            "level",
            "duration_minutes",
            "target_word_count",
            "created_by",
            "pipeline_type",
            "status",
            "scene",
            "dialogue",
            "dialogue_item_count",
            "dialogue_word_count",
            "estimated_minutes",
            "timeline",
            "vocabulary",
            "grammar_notes",
            "useful_expressions",
            "manual_conversation_payload",
            "audio_path",
            "subtitle_path",
            "video_path",
            "youtube_title",
            "youtube_description",
            "youtube_tags",
            "youtube_video_id",
            "episode_plan",
            "sections",
            "pipeline_events",
            "error_message",
            "created_at",
            "updated_at",
        ]

    def get_created_by(self, obj):
        return self._get_created_by(obj)

    def get_scene(self, obj):
        return self._get_script_payload(obj).get("scene")

    def get_dialogue(self, obj):
        return self._get_script_payload(obj).get("dialogue") or []

    def get_dialogue_word_count(self, obj):
        return self._get_dialogue_word_count(obj)

    def get_dialogue_item_count(self, obj):
        return self._get_dialogue_item_count(obj)

    def get_estimated_minutes(self, obj):
        word_count = self.get_dialogue_word_count(obj)

        if word_count == 0:
            return 0

        return round(word_count / 150, 2)

    def get_timeline(self, obj):
        return self._get_script_payload(obj).get("timeline") or []

    def get_manual_conversation_payload(self, obj):
        return self._get_script_payload(obj).get("manual_conversation_payload")

    def get_vocabulary(self, obj):
        return self._get_learning_payload(obj).get("vocabulary") or []

    def get_grammar_notes(self, obj):
        return self._get_learning_payload(obj).get("grammar_notes") or []

    def get_useful_expressions(self, obj):
        return self._get_learning_payload(obj).get("useful_expressions") or []

    def get_audio_path(self, obj):
        return self._get_media_payload(obj).get("audio_path")

    def get_subtitle_path(self, obj):
        return self._get_media_payload(obj).get("subtitle_path")

    def get_video_path(self, obj):
        return self._get_media_payload(obj).get("video_path")

    def get_youtube_title(self, obj):
        return self._get_publication_payload(obj).get("title")

    def get_youtube_description(self, obj):
        return self._get_publication_payload(obj).get("description")

    def get_youtube_tags(self, obj):
        return self._get_publication_payload(obj).get("tags") or []

    def get_youtube_video_id(self, obj):
        return self._get_publication_payload(obj).get("video_id")


class ContentListSerializer(
    ContentArtifactSerializerMixin,
    serializers.ModelSerializer,
):
    created_by = serializers.SerializerMethodField()
    dialogue_word_count = serializers.SerializerMethodField()
    section_count = serializers.SerializerMethodField()

    class Meta:
        model = Content
        fields = [
            "id",
            "title",
            "topic",
            "language",
            "level",
            "duration_minutes",
            "target_word_count",
            "created_by",
            "pipeline_type",
            "status",
            "dialogue_word_count",
            "section_count",
            "error_message",
            "created_at",
            "updated_at",
        ]

    def get_created_by(self, obj):
        return self._get_created_by(obj)

    def get_dialogue_word_count(self, obj):
        return self._get_dialogue_word_count(obj)

    def get_section_count(self, obj):
        return obj.sections.count()


class ContentStatusSerializer(serializers.ModelSerializer):
    progress = serializers.SerializerMethodField()
    current_step = serializers.SerializerMethodField()
    section_summary = serializers.SerializerMethodField()
    latest_events = serializers.SerializerMethodField()
    script_quality = serializers.SerializerMethodField()

    class Meta:
        model = Content
        fields = [
            "id",
            "pipeline_type",
            "status",
            "progress",
            "current_step",
            "script_quality",
            "section_summary",
            "latest_events",
            "error_message",
            "updated_at",
        ]

    def get_progress(self, obj):
        progress_map = {
            "pending": 0,

            "waiting_manual_conversation": 5,
            "manual_conversation_validating": 10,
            "manual_conversation_ready": 20,

            "planning": 5,
            "plan_generated": 10,
            "sections_generating": 15,
            "sections_generated": 25,
            "dialogue_polishing": 30,
            "dialogue_generated": 35,

            "script_quality_failed": 36,
            "script_quality_passed": 40,

            "timeline_generated": 50,
            "audio_generated": 65,
            "subtitle_generated": 78,
            "video_rendered": 88,

            "metadata_generated": 94,
            "uploaded": 98,

            "done": 100,
            "failed": 100,
        }

        return progress_map.get(obj.status, 0)

    def get_current_step(self, obj):
        step_map = {
            "pending": "Waiting to start",

            "waiting_manual_conversation": "Waiting for manual conversation",
            "manual_conversation_validating": "Validating manual conversation",
            "manual_conversation_ready": "Manual conversation is ready",

            "planning": "Creating episode plan",
            "plan_generated": "Episode plan generated",
            "sections_generating": "Generating dialogue sections",
            "sections_generated": "Dialogue sections generated",
            "dialogue_polishing": "Assembling final dialogue",
            "dialogue_generated": "Dialogue generated",

            "script_quality_failed": "Script quality failed. Media pipeline stopped.",
            "script_quality_passed": "Script quality passed. Media pipeline can continue.",

            "timeline_generated": "Timeline generated",
            "audio_generated": "Audio generated",
            "subtitle_generated": "Subtitles generated",
            "video_rendered": "Video rendered",
            "metadata_generated": "YouTube metadata generated",
            "uploaded": "Uploaded",
            "done": "Completed",
            "failed": "Failed",
        }

        return step_map.get(obj.status, obj.status)

    def get_section_summary(self, obj):
        sections = obj.sections.all()

        return {
            "total": sections.count(),
            "pending": sections.filter(status="pending").count(),
            "generating": sections.filter(status="generating").count(),
            "generated": sections.filter(status="generated").count(),
            "reviewing": sections.filter(status="reviewing").count(),
            "review_passed": sections.filter(status="review_passed").count(),
            "review_failed": sections.filter(status="review_failed").count(),
            "rewriting": sections.filter(status="rewriting").count(),
            "ready": sections.filter(status="ready").count(),
            "ready_with_warnings": sections.filter(status="ready_with_warnings").count(),
            "failed": sections.filter(status="failed").count(),
        }

    def get_latest_events(self, obj):
        events = obj.pipeline_events.order_by("-created_at")[:10]

        return ContentPipelineEventSerializer(events, many=True).data

    def get_script_quality(self, obj):
        quality_event = (
            obj.pipeline_events.filter(
                status__in=[
                    "script_quality_checked",
                    "script_quality_passed",
                    "script_quality_failed",
                ]
            )
            .order_by("-created_at")
            .first()
        )

        if not quality_event:
            return {
                "available": False,
                "passes": None,
                "message": "Script quality has not been checked yet.",
                "report": None,
            }

        report = quality_event.metadata or {}

        return {
            "available": True,
            "passes": report.get("passes"),
            "event_status": quality_event.status,
            "message": quality_event.message,
            "checked_at": quality_event.created_at,
            "summary": {
                "word_count": report.get("word_count"),
                "target_word_count": report.get("target_word_count"),
                "word_ratio": report.get("word_ratio"),
                "estimated_minutes": report.get("estimated_minutes"),
                "duration_minutes": report.get("duration_minutes"),
                "estimated_minute_ratio": report.get("estimated_minute_ratio"),
                "warning_section_count": report.get("warning_section_count"),
                "failed_section_count": report.get("failed_section_count"),
                "low_score_section_count": report.get("low_score_section_count"),
            },
            "problems": report.get("problems", []),
            "thresholds": report.get("thresholds", {}),
            "warning_sections": report.get("warning_sections", []),
            "failed_sections": report.get("failed_sections", []),
            "low_score_sections": report.get("low_score_sections", []),
        }


class ContentScriptGenerateSerializer(serializers.Serializer):
    reset = serializers.BooleanField(required=False, default=True)