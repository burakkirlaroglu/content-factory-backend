# apps/settings/views.py

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminRole
from apps.accounts.throttles import AdminActionRateThrottle
from apps.settings.serializers import AppSettingSerializer
from apps.settings.services import (
    AppSettingService,
    InvalidAppSettingValueError,
    UnknownAppSettingError,
)


class AppSettingListAPIView(APIView):
    permission_classes = [IsAdminRole]
    throttle_classes = [AdminActionRateThrottle]
    def get(self, request):
        settings = AppSettingService.list_settings()
        serializer = AppSettingSerializer(settings, many=True)

        return Response(serializer.data, status=status.HTTP_200_OK)


class AppSettingDetailAPIView(APIView):
    permission_classes = [IsAdminRole]
    throttle_classes = [AdminActionRateThrottle]
    def patch(self, request, key: str):
        value = request.data.get("value")

        if value is None:
            return Response(
                {"detail": "Field 'value' is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            setting = AppSettingService.set_value(
                key=key,
                value=value,
            )
        except UnknownAppSettingError:
            return Response(
                {"detail": f"Unknown setting key: {key}"},
                status=status.HTTP_404_NOT_FOUND,
            )
        except InvalidAppSettingValueError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = AppSettingSerializer(setting)

        return Response(serializer.data, status=status.HTTP_200_OK)