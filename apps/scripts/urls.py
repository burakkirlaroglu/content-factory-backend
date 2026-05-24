from django.urls import path

from apps.scripts.views import (
    ContentEpisodePlanAPIView,
    ContentScriptAPIView,
    ContentSectionDetailAPIView,
    ContentSectionsAPIView,
)

urlpatterns = [
    path(
        "contents/<int:content_id>/script/",
        ContentScriptAPIView.as_view(),
        name="content-script",
    ),
    path(
        "contents/<int:content_id>/plan/",
        ContentEpisodePlanAPIView.as_view(),
        name="content-episode-plan",
    ),
    path(
        "contents/<int:content_id>/sections/",
        ContentSectionsAPIView.as_view(),
        name="content-sections",
    ),
    path(
        "contents/<int:content_id>/sections/<int:section_id>/",
        ContentSectionDetailAPIView.as_view(),
        name="content-section-detail",
    ),
]