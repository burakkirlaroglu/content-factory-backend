# config/urls.py

from django.contrib import admin
from django.urls import include, path

from apps.devtools.views import HealthCheckAPIView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("apps.content.urls")),
    path("api/", include("apps.learning.urls")),
    path("api/", include("apps.short.urls")),
    path("api/", include("apps.scripts.urls")),
    path("api/", include("apps.pipelines.urls")),
    path("api/", include("apps.media.urls")),
    path("api/", include("apps.publishing.urls")),
    path("api/devtools/", include("apps.devtools.urls")),
    path("api/health/", HealthCheckAPIView.as_view(), name="health-check"),
    path("api/", include("apps.settings.urls")),
    path("api/auth/", include("apps.accounts.urls")),
]