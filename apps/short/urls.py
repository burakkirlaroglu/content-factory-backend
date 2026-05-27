from django.urls import path

from apps.short.views import (
    ContentMockShortGenerateAPIView,
    ContentShortDetailAPIView,
    ContentShortSourcesAPIView,
    ContentShortsAPIView, ContentShortGeneratedMediaDownloadAPIView,
)

urlpatterns = [
    path(
        "contents/<int:content_id>/shorts/",
        ContentShortsAPIView.as_view(),
        name="content-shorts",
    ),
    path(
        "contents/<int:content_id>/shorts/sources/",
        ContentShortSourcesAPIView.as_view(),
        name="content-shorts-sources",
    ),
    path(
        "contents/<int:content_id>/shorts/generate-mock/",
        ContentMockShortGenerateAPIView.as_view(),
        name="content-shorts-generate-mock",
    ),
    path(
        "contents/<int:content_id>/shorts/<int:short_id>/",
        ContentShortDetailAPIView.as_view(),
        name="content-short-detail",
    ),
    path(
        "shorts/<int:short_id>/download/<str:asset_type>/",
        ContentShortGeneratedMediaDownloadAPIView.as_view(),
        name="short-generated-media-download",
    ),
]