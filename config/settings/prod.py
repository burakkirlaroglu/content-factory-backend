# config/settings/prod.py

import os
import re
import sentry_sdk
from sentry_sdk.integrations.celery import CeleryIntegration
from sentry_sdk.integrations.django import DjangoIntegration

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


# ---------------------------------------------------------------------
# Production sentry
# ---------------------------------------------------------------------

def _mask_sentry_text(value: str) -> str:
    patterns = [
        r"sk-[A-Za-z0-9_\-]+",
        r"Bearer\s+[A-Za-z0-9_\-\.]+",
        r"(?i)(api[_-]?key|token|secret|password|authorization)\s*[:=]\s*[^,\s]+",
    ]

    masked = value

    for pattern in patterns:
        masked = re.sub(pattern, "[Filtered]", masked)

    return masked


def before_send_sentry_event(event, hint):
    request = event.get("request")

    if isinstance(request, dict):
        request.pop("data", None)
        request.pop("cookies", None)

        headers = request.get("headers")

        if isinstance(headers, dict):
            for key in list(headers.keys()):
                if key.lower() in {
                    "authorization",
                    "cookie",
                    "x-csrftoken",
                    "x-api-key",
                    "proxy-authorization",
                }:
                    headers[key] = "[Filtered]"

    event.pop("user", None)

    breadcrumbs = event.get("breadcrumbs")

    if isinstance(breadcrumbs, dict):
        breadcrumbs.pop("values", None)

    exception = event.get("exception")

    if isinstance(exception, dict):
        values = exception.get("values")

        if isinstance(values, list):
            for item in values:
                if isinstance(item, dict) and isinstance(item.get("value"), str):
                    item["value"] = _mask_sentry_text(item["value"])

    if isinstance(event.get("message"), str):
        event["message"] = _mask_sentry_text(event["message"])

    for section_name in ("extra", "contexts"):
        section = event.get(section_name)

        if not isinstance(section, dict):
            continue

        for key in list(section.keys()):
            lowered = key.lower()

            if any(
                sensitive in lowered
                for sensitive in [
                    "payload",
                    "body",
                    "request",
                    "response",
                    "dialogue",
                    "conversation",
                    "prompt",
                    "token",
                    "secret",
                    "password",
                    "api_key",
                    "apikey",
                    "authorization",
                    "cookie",
                    "env",
                    "youtube",
                    "openai",
                    "elevenlabs",
                    "manual_conversation",
                    "manual_conversation_payload",
                ]
            ):
                section[key] = "[Filtered]"

    return event


SENTRY_DSN = os.getenv("SENTRY_DSN", "")

if SENTRY_DSN:
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[
            DjangoIntegration(),
            CeleryIntegration(),
        ],
        environment=os.getenv("SENTRY_ENVIRONMENT", "production"),
        release=os.getenv("SENTRY_RELEASE", ""),
        send_default_pii=False,
        before_send=before_send_sentry_event,
        traces_sample_rate=0.0,
        profiles_sample_rate=0.0,
        attach_stacktrace=True,
        max_breadcrumbs=0,
    )



TELEGRAM_NOTIFICATIONS_ENABLED = (
    os.getenv("TELEGRAM_NOTIFICATIONS_ENABLED", "false").lower() == "true"
)
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")