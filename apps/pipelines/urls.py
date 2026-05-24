from django.urls import path

from apps.pipelines.views import (
    ContentPipelineApproveAudioAPIView,
    ContentPipelineApproveQualityOverrideAPIView,
    ContentPipelineEventsAPIView,
    ContentPipelineResumeAPIView,
    ContentPipelineStateAPIView,
)

urlpatterns = [
    path(
        "contents/<int:content_id>/events/",
        ContentPipelineEventsAPIView.as_view(),
        name="content-events",
    ),
    path(
        "contents/<int:content_id>/pipeline/state/",
        ContentPipelineStateAPIView.as_view(),
        name="content-pipeline-state",
    ),
    path(
        "contents/<int:content_id>/pipeline/resume/",
        ContentPipelineResumeAPIView.as_view(),
        name="content-pipeline-resume",
    ),
    path(
        "contents/<int:content_id>/pipeline/approve-audio/",
        ContentPipelineApproveAudioAPIView.as_view(),
        name="content-pipeline-approve-audio",
    ),
    path(
        "contents/<int:content_id>/pipeline/approve-quality/",
        ContentPipelineApproveQualityOverrideAPIView.as_view(),
        name="content-pipeline-approve-quality",
    ),
]