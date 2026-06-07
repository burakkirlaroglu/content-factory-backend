# apps/accounts/throttles.py

from rest_framework.throttling import UserRateThrottle


class LoginRateThrottle(UserRateThrottle):
    scope = "auth_login"


class ReadRateThrottle(UserRateThrottle):
    scope = "read"


class GenerationRateThrottle(UserRateThrottle):
    scope = "generation"


class ExpensiveGenerationRateThrottle(UserRateThrottle):
    scope = "expensive_generation"


class PipelineActionRateThrottle(UserRateThrottle):
    scope = "pipeline_action"


class MediaDownloadRateThrottle(UserRateThrottle):
    scope = "media_download"


class AdminActionRateThrottle(UserRateThrottle):
    scope = "admin_action"


class DevtoolsRateThrottle(UserRateThrottle):
    scope = "devtools"