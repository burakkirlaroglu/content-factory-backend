from django.urls import path

from apps.content.views import (
    ContentCreateAPIView,
    ContentDetailAPIView,
    ContentListAPIView,
    ContentPipelineStartAPIView,
    ContentScriptGenerateAPIView,
    ContentStatusAPIView,
    ContentYouTubeUploadStartAPIView,
    ManualConversationPipelineStartAPIView,
    ManualConversationSubmitAPIView, ContentGeneratedMediaDownloadAPIView,
)

urlpatterns = [
    path("contents/", ContentListAPIView.as_view(), name="content-list"),
    path("contents/create/", ContentCreateAPIView.as_view(), name="content-create"),
    path("contents/<int:content_id>/", ContentDetailAPIView.as_view(), name="content-detail"),
    path("contents/<int:content_id>/status/", ContentStatusAPIView.as_view(), name="content-status"),

    path(
        "contents/<int:content_id>/generate-script/",
        ContentScriptGenerateAPIView.as_view(),
        name="content-generate-script",
    ),
    path(
        "contents/<int:content_id>/start-pipeline/",
        ContentPipelineStartAPIView.as_view(),
        name="content-start-pipeline",
    ),

    # Manual conversation flow
    path(
        "contents/<int:content_id>/manual-conversation/",
        ManualConversationSubmitAPIView.as_view(),
        name="manual-conversation-submit",
    ),
    path(
        "contents/<int:content_id>/manual-conversation/start-pipeline/",
        ManualConversationPipelineStartAPIView.as_view(),
        name="manual-conversation-start-pipeline",
    ),

    # YouTube upload flow
    path(
        "contents/<int:content_id>/youtube/upload/",
        ContentYouTubeUploadStartAPIView.as_view(),
        name="content-youtube-upload",
    ),

    path(
        "contents/<int:content_id>/download/<str:asset_type>/",
        ContentGeneratedMediaDownloadAPIView.as_view(),
        name="content-generated-media-download",
    ),
]