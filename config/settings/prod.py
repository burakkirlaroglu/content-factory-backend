# config/settings/prod.py

import os

from .base import *


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------

def split_env_list(value: str | None) -> list[str]:
    if not value:
        return []

    return [
        item.strip()
        for item in value.split(",")
        if item.strip()
    ]


def env_bool(name: str, default: bool = False) -> bool:
    raw_value = os.getenv(name)

    if raw_value is None:
        return default

    return raw_value.strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


# ---------------------------------------------------------------------
# Core production settings
# ---------------------------------------------------------------------

DEBUG = False

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY must be set in production.")

if SECRET_KEY.startswith("django-insecure-") or len(SECRET_KEY) < 50:
    raise RuntimeError(
        "SECRET_KEY is not safe for production. "
        "Generate a long random SECRET_KEY with at least 50 characters."
    )


ALLOWED_HOSTS = split_env_list(
    os.getenv("ALLOWED_HOSTS")
)

if not ALLOWED_HOSTS:
    raise RuntimeError("ALLOWED_HOSTS must be set in production.")


# ---------------------------------------------------------------------
# CSRF / CORS
# ---------------------------------------------------------------------

CSRF_TRUSTED_ORIGINS = split_env_list(
    os.getenv("CSRF_TRUSTED_ORIGINS")
)

CORS_ALLOWED_ORIGINS = split_env_list(
    os.getenv("CORS_ALLOWED_ORIGINS")
)


# ---------------------------------------------------------------------
# HTTPS / reverse proxy
# ---------------------------------------------------------------------

SECURE_PROXY_SSL_HEADER = (
    "HTTP_X_FORWARDED_PROTO",
    "https",
)

USE_X_FORWARDED_HOST = True

SECURE_SSL_REDIRECT = env_bool(
    "SECURE_SSL_REDIRECT",
    default=True,
)


# ---------------------------------------------------------------------
# Secure cookies
# ---------------------------------------------------------------------

SESSION_COOKIE_SECURE = env_bool(
    "SESSION_COOKIE_SECURE",
    default=True,
)

CSRF_COOKIE_SECURE = env_bool(
    "CSRF_COOKIE_SECURE",
    default=True,
)

SESSION_COOKIE_HTTPONLY = True

# Keep this False if the frontend needs to read the CSRF cookie.
# For classic Django/DRF + browser CSRF flow, this usually stays False.
CSRF_COOKIE_HTTPONLY = env_bool(
    "CSRF_COOKIE_HTTPONLY",
    default=False,
)

SESSION_COOKIE_SAMESITE = os.getenv(
    "SESSION_COOKIE_SAMESITE",
    "Lax",
)

CSRF_COOKIE_SAMESITE = os.getenv(
    "CSRF_COOKIE_SAMESITE",
    "Lax",
)


# ---------------------------------------------------------------------
# HSTS
# ---------------------------------------------------------------------
# Important:
# Enable HSTS only when the site is fully served over HTTPS.
# Start with a low value, then increase after production verification.
#
# Suggested rollout:
#   SECURE_HSTS_SECONDS=3600       # first production deploy
#   SECURE_HSTS_SECONDS=86400      # after verification
#   SECURE_HSTS_SECONDS=2592000    # later
#   SECURE_HSTS_SECONDS=31536000   # mature production
#
# Keep preload=false until you are absolutely sure.

SECURE_HSTS_SECONDS = int(
    os.getenv(
        "SECURE_HSTS_SECONDS",
        "3600",
    )
)

SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool(
    "SECURE_HSTS_INCLUDE_SUBDOMAINS",
    default=False,
)

SECURE_HSTS_PRELOAD = env_bool(
    "SECURE_HSTS_PRELOAD",
    default=False,
)


# ---------------------------------------------------------------------
# Browser security headers
# ---------------------------------------------------------------------

SECURE_CONTENT_TYPE_NOSNIFF = True

SECURE_REFERRER_POLICY = os.getenv(
    "SECURE_REFERRER_POLICY",
    "same-origin",
)

X_FRAME_OPTIONS = "DENY"


# ---------------------------------------------------------------------
# Production static/media
# ---------------------------------------------------------------------

STATIC_ROOT = os.getenv(
    "STATIC_ROOT",
    str(BASE_DIR / "staticfiles"),
)

MEDIA_ROOT = os.getenv(
    "MEDIA_ROOT",
    str(BASE_DIR / "media"),
)