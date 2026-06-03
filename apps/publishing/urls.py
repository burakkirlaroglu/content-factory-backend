from django.urls import path

from apps.publishing.views import ContentExportMetadataAPIView

urlpatterns = [
    path(
        "contents/<int:content_id>/export-metadata/",
        ContentExportMetadataAPIView.as_view(),
        name="content-export-metadata",
    ),
]