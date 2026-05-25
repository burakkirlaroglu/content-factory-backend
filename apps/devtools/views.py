# apps/devtools/views.py

from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminRole
from apps.accounts.throttles import DevtoolsRateThrottle
from apps.devtools.services import InfraStatusService

from django.db import connection
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny

import redis
from django.conf import settings


class HealthCheckAPIView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        checks = {}
        errors = {}

        database_ok, database_error = self._check_database()
        redis_ok, redis_error = self._check_redis()

        checks["database"] = "ok" if database_ok else "error"
        checks["redis"] = "ok" if redis_ok else "error"

        if database_error:
            errors["database"] = database_error

        if redis_error:
            errors["redis"] = redis_error

        is_ok = database_ok and redis_ok

        response_data = {
            "status": "ok" if is_ok else "degraded",
            "app": "content-factory",
            "checked_at": timezone.now().isoformat(),
            "checks": checks,
        }

        if errors:
            response_data["errors"] = errors

        return Response(
            response_data,
            status=status.HTTP_200_OK if is_ok else status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    @staticmethod
    def _check_database():
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()

            return True, None
        except Exception as exc:
            return False, str(exc)

    @staticmethod
    def _check_redis():
        try:
            client = redis.Redis.from_url(
                settings.CELERY_BROKER_URL,
                socket_connect_timeout=2,
                socket_timeout=2,
            )
            client.ping()

            return True, None
        except Exception as exc:
            return False, str(exc)


class InfraStatusAPIView(APIView):
    permission_classes = [IsAdminRole]
    throttle_classes = [DevtoolsRateThrottle]

    def get(self, request):
        data = InfraStatusService.get_status()
        return Response(data)