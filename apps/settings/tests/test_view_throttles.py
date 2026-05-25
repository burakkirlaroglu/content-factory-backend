# apps/settings/tests/test_view_throttles.py

from apps.accounts.throttles import AdminActionRateThrottle
from apps.settings.views import AppSettingDetailAPIView, AppSettingListAPIView


def test_app_settings_views_use_admin_action_throttle():
    assert AdminActionRateThrottle in AppSettingListAPIView.throttle_classes
    assert AdminActionRateThrottle in AppSettingDetailAPIView.throttle_classes