from django.urls import path

from apps.publishing.views import ContentYouTubePublicationAPIView

urlpatterns = [
    path(
        "contents/<int:content_id>/youtube/",
        ContentYouTubePublicationAPIView.as_view(),
        name="content-youtube-publication",
    ),
]