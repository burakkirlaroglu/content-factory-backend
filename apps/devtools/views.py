from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminRole
from apps.accounts.throttles import DevtoolsRateThrottle
from apps.devtools.services import InfraStatusService


class InfraStatusAPIView(APIView):
    permission_classes = [IsAdminRole]
    throttle_classes = [DevtoolsRateThrottle]

    def get(self, request):
        data = InfraStatusService.get_status()
        return Response(data)