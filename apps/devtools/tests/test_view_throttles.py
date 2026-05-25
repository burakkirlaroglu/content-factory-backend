# apps/devtools/tests/test_view_throttles.py

from apps.accounts.throttles import DevtoolsRateThrottle
from apps.devtools.views import InfraStatusAPIView


def test_infra_status_uses_devtools_throttle():
    assert DevtoolsRateThrottle in InfraStatusAPIView.throttle_classes