# config/settings/prod.py

import os

from .base import *


DEBUG = False

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY must be set in production.")


def split_env_list(value: str | None) -> list[str]:
    if not value:
        return []

    return [
        item.strip()
        for item in value.split(",")
        if item.strip()
    ]


ALLOWED_HOSTS = split_env_list(os.getenv("ALLOWED_HOSTS"))

CSRF_TRUSTED_ORIGINS = split_env_list(
    os.getenv("CSRF_TRUSTED_ORIGINS")
)

CORS_ALLOWED_ORIGINS = split_env_list(
    os.getenv("CORS_ALLOWED_ORIGINS")
)

if not ALLOWED_HOSTS:
    raise RuntimeError("ALLOWED_HOSTS must be set in production.")


# ---------------------------------------------------------------------
# Production security
# ---------------------------------------------------------------------

SECURE_PROXY_SSL_HEADER = (
    "HTTP_X_FORWARDED_PROTO",
    "https",
)

SESSION_COOKIE_SECURE = os.getenv(
    "SESSION_COOKIE_SECURE",
    "true",
).lower() == "true"

CSRF_COOKIE_SECURE = os.getenv(
    "CSRF_COOKIE_SECURE",
    "true",
).lower() == "true"

SECURE_SSL_REDIRECT = os.getenv(
    "SECURE_SSL_REDIRECT",
    "true",
).lower() == "true"

SECURE_HSTS_SECONDS = int(
    os.getenv(
        "SECURE_HSTS_SECONDS",
        "31536000",
    )
)
SECURE_HSTS_INCLUDE_SUBDOMAINS = os.getenv(
    "SECURE_HSTS_INCLUDE_SUBDOMAINS",
    "true",
).lower() == "true"

SECURE_HSTS_PRELOAD = os.getenv(
    "SECURE_HSTS_PRELOAD",
    "false",
).lower() == "true"

SECURE_CONTENT_TYPE_NOSNIFF = True

X_FRAME_OPTIONS = "DENY"


# ---------------------------------------------------------------------
# Production static/media
# ---------------------------------------------------------------------

STATIC_ROOT = os.getenv("STATIC_ROOT", str(BASE_DIR / "staticfiles"))
MEDIA_ROOT = os.getenv("MEDIA_ROOT", str(BASE_DIR / "media"))