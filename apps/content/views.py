# apps/content/views.py
from pathlib import Path

from django.http import FileResponse
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.exceptions import ValidationError, PermissionDenied, NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanGenerateContent, CanViewContent, IsAdminRole, CanDownloadGeneratedMedia
from apps.content.exceptions import (
    ContentAlreadyUploadedToYouTube,
    ContentNotReadyForYouTubeUpload,
    ContentVideoPathMissing,
    InvalidManualConversationContent,
    ManualConversationMissing,
    ManualConversationPipelineStartNotAllowed,
    ManualConversationScriptGenerationNotAllowed,
    SceneMissing,
)
from apps.content.models import Content
from apps.content.serializers import (
    ContentCreateSerializer,
    ContentDetailSerializer,
    ContentListSerializer,
    ContentScriptGenerateSerializer,
    ContentStatusSerializer,
    ManualConversationSubmitSerializer,
)
from apps.content.services.content_creation_service import ContentCreationService
from apps.content.tasks import (
    apply_manual_conversation,
    run_content_pipeline,
    run_manual_conversation_pipeline,
    upload_to_youtube,
)
from apps.media.services.file_output_guard import FileOutputGuard, GeneratedFileEmptyError, GeneratedFileMissingError
from apps.media.services.media_asset_service import MediaAssetService
from apps.pipelines.services.pipeline_event_service import PipelineEventService
from apps.publishing.services.publication_service import YouTubePublicationService
from apps.scripts.services.dialogue_service import DialogueService
from apps.scripts.services.script_data_service import ScriptDataService
from apps.accounts.throttles import (
    AdminActionRateThrottle,
    ExpensiveGenerationRateThrottle,
    GenerationRateThrottle,
    ReadRateThrottle,
)


class ContentCreateAPIView(APIView):
    permission_classes = [CanGenerateContent]
    throttle_classes = [GenerationRateThrottle]

    def post(self, request):
        serializer = ContentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = ContentCreationService.create(
            serializer,
            user=request.user,
        )

        response_serializer = ContentDetailSerializer(result.content)

        response_data = {
            "content": response_serializer.data,
            "task_id": result.task_id,
        }

        if result.script_result is not None:
            response_data["script_result"] = {
                "dialogue_item_count": len(result.script_result.get("dialogue", [])),
                "scene": result.script_result.get("scene", ""),
            }

        return Response(
            response_data,
            status=status.HTTP_201_CREATED,
        )


class ContentListAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]

    def get(self, request):
        queryset = Content.objects.all().order_by("-created_at")

        serializer = ContentListSerializer(queryset, many=True)
        return Response(serializer.data)


class ContentDetailAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]

    def get(self, request, content_id):
        content = get_object_or_404(
            Content.objects.prefetch_related(
                "sections",
                "pipeline_events",
            ),
            id=content_id,
        )

        serializer = ContentDetailSerializer(content)
        return Response(serializer.data)


class ContentStatusAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]

    def get(self, request, content_id):
        content = get_object_or_404(
            Content.objects.prefetch_related(
                "sections",
                "pipeline_events",
            ),
            id=content_id,
        )

        serializer = ContentStatusSerializer(content)
        return Response(serializer.data)


class ContentScriptGenerateAPIView(APIView):
    permission_classes = [CanGenerateContent]
    throttle_classes = [ExpensiveGenerationRateThrottle]

    def post(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        if content.pipeline_type == "manual_conversation":
            raise ManualConversationScriptGenerationNotAllowed()

        serializer = ContentScriptGenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = DialogueService.generate(content)

        content.refresh_from_db()

        response_serializer = ContentDetailSerializer(content)

        return Response(
            {
                "content": response_serializer.data,
                "result": {
                    "scene": result.get("scene", ""),
                    "dialogue_item_count": len(result.get("dialogue", [])),
                    "vocabulary_count": len(result.get("vocabulary", [])),
                    "grammar_notes_count": len(result.get("grammar_notes", [])),
                    "useful_expressions_count": len(
                        result.get("useful_expressions", [])
                    ),
                },
            },
            status=status.HTTP_200_OK,
        )


class ContentPipelineStartAPIView(APIView):
    """
    Existing content için full auto pipeline başlatır.
    Manual conversation content için bu endpoint kullanılmaz.
    """

    permission_classes = [CanGenerateContent]
    throttle_classes = [ExpensiveGenerationRateThrottle]

    def post(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        if content.pipeline_type == "manual_conversation":
            raise ManualConversationPipelineStartNotAllowed()

        task = run_content_pipeline(content.id)

        return Response(
            {
                "content_id": content.id,
                "task_id": task.id,
                "status": content.status,
            },
            status=status.HTTP_202_ACCEPTED,
        )


class ManualConversationSubmitAPIView(APIView):
    """
    Manuel conversation JSON alır ve Content içine işler.

    Bu endpoint video üretmez.
    Sadece conversation'ı validate eder ve kaydeder.
    """

    permission_classes = [CanGenerateContent]
    throttle_classes = [GenerationRateThrottle]

    def post(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        if content.pipeline_type != "manual_conversation":
            raise InvalidManualConversationContent()

        serializer = ManualConversationSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        task = apply_manual_conversation.delay(
            content.id,
            serializer.validated_data,
        )

        return Response(
            {
                "content_id": content.id,
                "task_id": task.id,
                "message": "Manual conversation submitted for validation.",
            },
            status=status.HTTP_202_ACCEPTED,
        )


class ManualConversationPipelineStartAPIView(APIView):
    """
    Manuel conversation hazır olduktan sonra media pipeline başlatır.

    Akış:
    validate_script_quality
    generate_timeline
    generate_audio
    generate_subtitle
    render_video
    generate_metadata
    finalize_content
    """

    permission_classes = [CanGenerateContent]
    throttle_classes = [GenerationRateThrottle]

    def post(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        if content.pipeline_type != "manual_conversation":
            return Response(
                {
                    "detail": (
                        "This content is not configured for manual_conversation pipeline."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        script_payload = ScriptDataService.get_payload_for_content(content)

        if not script_payload.get("dialogue"):
            raise ManualConversationMissing()

        if not script_payload.get("scene"):
            raise SceneMissing()

        task = run_manual_conversation_pipeline(content.id)

        return Response(
            {
                "content_id": content.id,
                "task_id": task.id,
                "status": content.status,
                "message": "Manual conversation media pipeline started.",
            },
            status=status.HTTP_202_ACCEPTED,
        )


class ContentYouTubeUploadStartAPIView(APIView):
    """
    Existing content için YouTube upload task'ını başlatır.

    Bu endpoint upload işlemini senkron yapmaz.
    Sadece mevcut upload_to_youtube Celery task'ını kuyruğa atar.
    """

    permission_classes = [IsAdminRole]
    throttle_classes = [AdminActionRateThrottle]

    def post(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        if content.status != "done":
            raise ContentNotReadyForYouTubeUpload(
                detail={
                    "detail": ContentNotReadyForYouTubeUpload.default_detail,
                    "current_status": content.status,
                }
            )

        media_payload = MediaAssetService.get_payload_for_content(content)
        publication_payload = YouTubePublicationService.get_payload_for_content(content)

        video_path = media_payload.get("video_path")
        youtube_video_id = publication_payload.get("video_id")
        youtube_title = publication_payload.get("title")

        if not video_path:
            raise ContentVideoPathMissing()

        if youtube_video_id:
            raise ContentAlreadyUploadedToYouTube(
                detail={
                    "detail": ContentAlreadyUploadedToYouTube.default_detail,
                    "content_id": content.id,
                    "youtube_video_id": youtube_video_id,
                    "status": content.status,
                }
            )

        PipelineEventService.create(
            content_id=content.id,
            status="youtube_upload_queued",
            message="YouTube upload task has been queued.",
            metadata={
                "video_path": video_path,
                "youtube_title": youtube_title,
            },
        )

        task = upload_to_youtube.delay(content.id)

        return Response(
            {
                "content_id": content.id,
                "task_id": task.id,
                "status": content.status,
                "message": "YouTube upload task queued.",
            },
            status=status.HTTP_202_ACCEPTED,
        )


class ContentGeneratedMediaDownloadAPIView(APIView):
    """
    Secure generated media download endpoint.

    Supported asset types:
    - audio
    - subtitle
    - video

    Storage is still local filesystem/domain path based at this stage.
    Object storage / presigned URL support will be added later.
    """

    permission_classes = [CanDownloadGeneratedMedia]
    throttle_classes = [ReadRateThrottle]

    ASSET_FIELD_MAP = {
        "audio": "audio_path",
        "subtitle": "subtitle_path",
        "video": "video_path",
    }

    CONTENT_TYPE_MAP = {
        "audio": "audio/mpeg",
        "subtitle": "text/plain",
        "video": "video/mp4",
    }

    def get(self, request, content_id, asset_type):
        if asset_type not in self.ASSET_FIELD_MAP:
            raise ValidationError(
                {
                    "detail": "Unsupported asset type.",
                    "allowed_asset_types": list(self.ASSET_FIELD_MAP.keys()),
                }
            )

        content = get_object_or_404(Content, id=content_id)

        self.check_object_permissions(request, content)

        media_payload = MediaAssetService.get_payload_for_content(content)
        asset_field = self.ASSET_FIELD_MAP[asset_type]
        asset_path = media_payload.get(asset_field)

        if not asset_path:
            raise NotFound(
                {
                    "detail": f"{asset_type} file is not available.",
                    "asset_type": asset_type,
                }
            )

        try:
            file_path = FileOutputGuard.assert_exists_and_not_empty(
                asset_path,
                label=f"Generated {asset_type}",
            )
        except (GeneratedFileMissingError, GeneratedFileEmptyError) as exc:
            raise NotFound(
                {
                    "detail": str(exc),
                    "asset_type": asset_type,
                    "path": asset_path,
                }
            ) from exc

        filename = Path(file_path).name

        return FileResponse(
            open(file_path, "rb"),
            as_attachment=True,
            filename=filename,
            content_type=self.CONTENT_TYPE_MAP.get(
                asset_type,
                "application/octet-stream",
            ),
        )