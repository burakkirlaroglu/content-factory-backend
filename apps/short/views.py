from pathlib import Path

from django.http import FileResponse
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanViewContent, CanGenerateContent, CanDownloadGeneratedMedia
from apps.accounts.throttles import ReadRateThrottle, GenerationRateThrottle
from apps.content.models import Content
from apps.media.services.file_output_guard import GeneratedFileMissingError, GeneratedFileEmptyError, FileOutputGuard
from apps.media.services.media_temp_path_service import MediaTempPathService
from apps.media.storage.service import GeneratedMediaStorageService
from apps.short.models import ContentShort
from apps.short.serializers import (
    ContentShortSerializer,
    GenerateMockShortSerializer,
)
from apps.short.services.short_source_service import ShortSourceService
from apps.short.tasks import create_mock_short_for_content


class ContentShortsAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]
    def get(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        shorts = ContentShort.objects.filter(
            content=content,
        ).order_by("-created_at")

        serializer = ContentShortSerializer(shorts, many=True)

        return Response(
            {
                "content_id": content.id,
                "count": shorts.count(),
                "shorts": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class ContentShortSourcesAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]
    def get(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        sources = ShortSourceService.list_sources(content)

        return Response(
            {
                "content_id": content.id,
                "sources": sources,
            },
            status=status.HTTP_200_OK,
        )


class ContentMockShortGenerateAPIView(APIView):
    permission_classes = [CanGenerateContent]
    throttle_classes = [GenerationRateThrottle]
    def post(self, request, content_id):
        content = get_object_or_404(Content, id=content_id)

        serializer = GenerateMockShortSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        source_type = serializer.validated_data.get("source_type", "") or ""
        source_index = serializer.validated_data.get("source_index", None)

        try:
            short, task = create_mock_short_for_content(
                content_id=content.id,
                short_type=serializer.validated_data["short_type"],
                language_code=serializer.validated_data["language_code"],
                duration_seconds=serializer.validated_data["duration_seconds"],
                source_type=source_type,
                source_index=source_index,
            )
        except ValueError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        output_serializer = ContentShortSerializer(short)

        return Response(
            {
                "content_id": content.id,
                "short_id": short.id,
                "task_id": task.id,
                "short": output_serializer.data,
                "message": "Mock short generation started.",
            },
            status=status.HTTP_202_ACCEPTED,
        )


class ContentShortDetailAPIView(APIView):
    permission_classes = [CanViewContent]
    throttle_classes = [ReadRateThrottle]
    def get(self, request, content_id, short_id):
        short = get_object_or_404(
            ContentShort,
            id=short_id,
            content_id=content_id,
        )

        serializer = ContentShortSerializer(short)
        return Response(serializer.data, status=status.HTTP_200_OK)


class ContentShortGeneratedMediaDownloadAPIView(APIView):
    """
    Secure generated short media download endpoint.

    Supported asset types:
    - audio
    - video

    Generated media values are treated as storage keys.
    """

    permission_classes = [CanDownloadGeneratedMedia]
    throttle_classes = [ReadRateThrottle]

    ASSET_FIELD_MAP = {
        "audio": "audio_path",
        "video": "video_path",
    }

    CONTENT_TYPE_MAP = {
        "audio": "audio/mpeg",
        "video": "video/mp4",
    }

    FILENAME_MAP = {
        "audio": "short-audio.mp3",
        "video": "short-video.mp4",
    }

    def get(self, request, short_id, asset_type):
        if asset_type not in self.ASSET_FIELD_MAP:
            raise ValidationError(
                {
                    "detail": "Unsupported asset type.",
                    "allowed_asset_types": list(self.ASSET_FIELD_MAP.keys()),
                }
            )

        short = get_object_or_404(
            ContentShort.objects.select_related("content", "content__created_by"),
            id=short_id,
        )

        self.check_object_permissions(request, short)

        asset_field = self.ASSET_FIELD_MAP[asset_type]
        asset_key = getattr(short, asset_field, None)

        if not asset_key:
            raise NotFound(
                {
                    "detail": f"{asset_type} file is not available.",
                    "asset_type": asset_type,
                }
            )

        if not GeneratedMediaStorageService.exists(key=asset_key):
            raise NotFound(
                {
                    "detail": f"{asset_type} object does not exist in storage.",
                    "asset_type": asset_type,
                    "key": asset_key,
                }
            )

        destination_path = (
            MediaTempPathService.get_short_workdir(short.id)
            / "downloads"
            / self.FILENAME_MAP[asset_type]
        )

        downloaded_path = GeneratedMediaStorageService.download_file(
            key=asset_key,
            destination_path=destination_path,
        )

        FileOutputGuard.assert_exists_and_not_empty(
            downloaded_path,
            label=f"Downloaded short {asset_type}",
        )

        return FileResponse(
            open(downloaded_path, "rb"),
            as_attachment=True,
            filename=self.FILENAME_MAP[asset_type],
            content_type=self.CONTENT_TYPE_MAP.get(
                asset_type,
                "application/octet-stream",
            ),
        )