# apps/content/tests/test_view_throttles.py

from apps.accounts.throttles import (
    AdminActionRateThrottle,
    ExpensiveGenerationRateThrottle,
    GenerationRateThrottle,
    ReadRateThrottle,
)
from apps.content.views import (
    ContentCreateAPIView,
    ContentDetailAPIView,
    ContentListAPIView,
    ContentPipelineStartAPIView,
    ContentScriptGenerateAPIView,
    ContentStatusAPIView,
    ContentYouTubeUploadStartAPIView,
    ManualConversationPipelineStartAPIView,
    ManualConversationSubmitAPIView,
)


def test_content_read_views_use_read_throttle():
    assert ReadRateThrottle in ContentListAPIView.throttle_classes
    assert ReadRateThrottle in ContentDetailAPIView.throttle_classes
    assert ReadRateThrottle in ContentStatusAPIView.throttle_classes


def test_content_create_uses_generation_throttle():
    assert GenerationRateThrottle in ContentCreateAPIView.throttle_classes


def test_manual_conversation_submit_uses_generation_throttle():
    assert GenerationRateThrottle in ManualConversationSubmitAPIView.throttle_classes


def test_manual_conversation_pipeline_start_uses_generation_throttle():
    assert GenerationRateThrottle in ManualConversationPipelineStartAPIView.throttle_classes


def test_content_script_generate_uses_expensive_generation_throttle():
    assert ExpensiveGenerationRateThrottle in ContentScriptGenerateAPIView.throttle_classes


def test_content_pipeline_start_uses_expensive_generation_throttle():
    assert ExpensiveGenerationRateThrottle in ContentPipelineStartAPIView.throttle_classes


def test_youtube_upload_uses_admin_action_throttle():
    assert AdminActionRateThrottle in ContentYouTubeUploadStartAPIView.throttle_classes