# apps/accounts/tests/test_auth_throttling.py

from apps.accounts.throttles import LoginRateThrottle
from apps.accounts.views import LoginAPIView


def test_login_view_uses_login_rate_throttle():
    assert LoginRateThrottle in LoginAPIView.throttle_classes