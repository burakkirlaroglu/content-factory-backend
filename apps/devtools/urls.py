from django.urls import path

from apps.devtools.views import InfraStatusAPIView

urlpatterns = [
    path("infra/", InfraStatusAPIView.as_view(), name="devtools-infra"),
]