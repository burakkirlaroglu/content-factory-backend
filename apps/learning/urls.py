from django.urls import path

from apps.learning.views import (
    ContentLearningDataAPIView,
    ContentLearningPostDetailAPIView,
    ContentLearningPostsAPIView,
    ContentLearningPostsGenerateAPIView,
)

urlpatterns = [
    path(
        "contents/<int:content_id>/learning-data/",
        ContentLearningDataAPIView.as_view(),
        name="content-learning-data",
    ),
    path(
        "contents/<int:content_id>/learning-posts/generate/",
        ContentLearningPostsGenerateAPIView.as_view(),
        name="content-learning-posts-generate",
    ),
    path(
        "contents/<int:content_id>/learning-posts/",
        ContentLearningPostsAPIView.as_view(),
        name="content-learning-posts",
    ),
    path(
        "contents/<int:content_id>/learning-posts/<int:learning_post_id>/",
        ContentLearningPostDetailAPIView.as_view(),
        name="content-learning-post-detail",
    ),
]