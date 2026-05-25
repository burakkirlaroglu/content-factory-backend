# apps/accounts/tests/test_throttles.py

from apps.accounts.throttles import (
    AdminActionRateThrottle,
    DevtoolsRateThrottle,
    ExpensiveGenerationRateThrottle,
    GenerationRateThrottle,
    LoginRateThrottle,
    ReadRateThrottle,
)


def test_login_rate_throttle_scope():
    assert LoginRateThrottle.scope == "auth_login"


def test_read_rate_throttle_scope():
    assert ReadRateThrottle.scope == "read"


def test_generation_rate_throttle_scope():
    assert GenerationRateThrottle.scope == "generation"


def test_expensive_generation_rate_throttle_scope():
    assert ExpensiveGenerationRateThrottle.scope == "expensive_generation"


def test_admin_action_rate_throttle_scope():
    assert AdminActionRateThrottle.scope == "admin_action"


def test_devtools_rate_throttle_scope():
    assert DevtoolsRateThrottle.scope == "devtools"