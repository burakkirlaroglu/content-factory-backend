# config/settings/local.py

from .base import *


DEBUG = True

SECRET_KEY = SECRET_KEY or "local-dev-secret-key-change-me"

ALLOWED_HOSTS = [
    "*",
]

CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

CSRF_TRUSTED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


# Local development convenience.
# Docker Compose içindeyken db/redis hostları env ile zaten gelir.
DATABASES["default"]["HOST"] = os.getenv("POSTGRES_HOST", "db")
DATABASES["default"]["PORT"] = os.getenv("POSTGRES_PORT", "5432")

CELERY_BROKER_URL = os.getenv(
    "CELERY_BROKER_URL",
    "redis://redis:6379/0",
)
CELERY_RESULT_BACKEND = os.getenv(
    "CELERY_RESULT_BACKEND",
    "redis://redis:6379/0",
)