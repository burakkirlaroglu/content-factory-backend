from rest_framework.response import Response
from rest_framework.views import APIView

from apps.devtools.services import InfraStatusService


class InfraStatusAPIView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        data = InfraStatusService.get_status()
        return Response(data)