from django.urls import path

from apps.media.views import ContentMediaAssetAPIView

urlpatterns = [
    path(
        "contents/<int:content_id>/media/",
        ContentMediaAssetAPIView.as_view(),
        name="content-media-asset",
    ),
]