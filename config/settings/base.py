# config/settings/base.py

import os
from datetime import timedelta
from pathlib import Path

from config.celery_queues import CeleryQueue


BASE_DIR = Path(__file__).resolve().parent.parent.parent


# ---------------------------------------------------------------------
# Core
# ---------------------------------------------------------------------

SECRET_KEY = os.getenv("SECRET_KEY", "")

DEBUG = False

ALLOWED_HOSTS = []

CSRF_TRUSTED_ORIGINS = []

CORS_ALLOWED_ORIGINS = []


# ---------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Third-party
    "rest_framework",
    "rest_framework.authtoken",
    "corsheaders",

    # Local apps
    "apps.accounts.apps.AccountsConfig",
    "apps.content",
    "apps.learning.apps.LearningConfig",
    "apps.short.apps.ShortConfig",
    "apps.scripts.apps.ScriptsConfig",
    "apps.pipelines.apps.PipelinesConfig",
    "apps.media.apps.MediaConfig",
    "apps.publishing.apps.PublishingConfig",
    "apps.devtools",
    "apps.settings",
    "apps.notifications",
]


MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


ROOT_URLCONF = "config.urls"

WSGI_APPLICATION = "config.wsgi.application"

ASGI_APPLICATION = "config.asgi.application"


TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


# ---------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------

DATABASES = {
    "default": {
        "ENGINE": os.getenv(
            "DATABASE_ENGINE",
            "django.db.backends.postgresql",
        ),
        "NAME": os.getenv("POSTGRES_DB", "content_factory"),
        "USER": os.getenv("POSTGRES_USER", "content_factory"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", "content_factory"),
        "HOST": os.getenv("POSTGRES_HOST", "db"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
    }
}

REDIS_CACHE_URL = os.getenv("REDIS_CACHE_URL", default="redis://redis:6379/1")
KEY_PREFIX = os.getenv("KEY_PREFIX", "content_factory")

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_CACHE_URL,
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        },
        "KEY_PREFIX": KEY_PREFIX,
    }
}


# ---------------------------------------------------------------------
# Django REST Framework
# ---------------------------------------------------------------------

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.TokenAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "auth_login": os.getenv("THROTTLE_AUTH_LOGIN", "10/min"),
        "read": os.getenv("THROTTLE_READ", "120/min"),
        "generation": os.getenv("THROTTLE_GENERATION", "20/hour"),
        "expensive_generation": os.getenv(
            "THROTTLE_EXPENSIVE_GENERATION",
            "5/hour",
        ),
        "pipeline_action": os.getenv("THROTTLE_PIPELINE_ACTION", "20/hour"),
        "media_download": os.getenv("THROTTLE_MEDIA_DOWNLOAD", "30/min"),
        "admin_action": os.getenv("THROTTLE_ADMIN_ACTION", "30/hour"),
        "devtools": os.getenv("THROTTLE_DEVTOOLS", "60/min"),
    },
}


SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(
        hours=int(os.getenv("JWT_ACCESS_TOKEN_HOURS", "12"))
    ),
    "REFRESH_TOKEN_LIFETIME": timedelta(
        days=int(os.getenv("JWT_REFRESH_TOKEN_DAYS", "7"))
    ),
}


# ---------------------------------------------------------------------
# Password validation
# ---------------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]


# ---------------------------------------------------------------------
# Internationalization
# ---------------------------------------------------------------------

LANGUAGE_CODE = "en-us"

TIME_ZONE = os.getenv("TIME_ZONE", "UTC")

USE_I18N = True

USE_TZ = True


# ---------------------------------------------------------------------
# Static / Media
# ---------------------------------------------------------------------

STATIC_URL = "/static/"
STATIC_ROOT = os.getenv("STATIC_ROOT", str(BASE_DIR / "staticfiles"))

MEDIA_URL = "/media/"
MEDIA_ROOT = os.getenv("MEDIA_ROOT", str(BASE_DIR / "media"))


DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ---------------------------------------------------------------------
# Celery
# ---------------------------------------------------------------------

CELERY_WORKER_SEND_TASK_EVENTS = True
CELERY_TASK_SEND_SENT_EVENT = True
CELERY_TASK_TRACK_STARTED = True

CELERY_TASK_TIME_LIMIT = int(os.getenv("CELERY_TASK_TIME_LIMIT", "3600"))
CELERY_TASK_SOFT_TIME_LIMIT = int(
    os.getenv("CELERY_TASK_SOFT_TIME_LIMIT", "3300")
)

CELERY_WORKER_PREFETCH_MULTIPLIER = int(
    os.getenv("CELERY_WORKER_PREFETCH_MULTIPLIER", "1")
)

CELERY_TASK_ACKS_LATE = os.getenv(
    "CELERY_TASK_ACKS_LATE",
    "true",
).lower() == "true"

CELERY_BROKER_URL = os.getenv(
    "CELERY_BROKER_URL",
    "redis://redis:6379/0",
)
CELERY_RESULT_BACKEND = os.getenv(
    "CELERY_RESULT_BACKEND",
    "redis://redis:6379/0",
)
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE

CELERY_TASK_DEFAULT_QUEUE = CeleryQueue.DEFAULT

DEVTOOLS_CELERY_QUEUES = [
    CeleryQueue.DEFAULT,
    CeleryQueue.LLM,
    CeleryQueue.AUDIO,
    CeleryQueue.VIDEO,
]


# ---------------------------------------------------------------------
# External services
# ---------------------------------------------------------------------

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
ELEVEN_VOICE_EMMA = os.getenv("ELEVEN_VOICE_EMMA")
ELEVEN_VOICE_DAVID = os.getenv("ELEVEN_VOICE_DAVID")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")


# ---------------------------------------------------------------------
# Video generation settings
# ---------------------------------------------------------------------

INTRO_DURATION_SECONDS = float(os.getenv("INTRO_DURATION_SECONDS", "5.0"))
SPEECH_START_OFFSET_SECONDS = float(
    os.getenv("SPEECH_START_OFFSET_SECONDS", "5.0")
)
OUTRO_DURATION_SECONDS = float(os.getenv("OUTRO_DURATION_SECONDS", "6.0"))


# ---------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": (
                "%(asctime)s %(levelname)s "
                "%(name)s "
                "%(message)s"
            ),
        },
        "verbose": {
            "format": (
                "%(asctime)s %(levelname)s "
                "%(name)s "
                "pid=%(process)d "
                "thread=%(thread)d "
                "%(message)s"
            ),
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
        },
        "verbose_console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": LOG_LEVEL,
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "django.request": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
        "django.server": {
            "handlers": ["console"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "celery": {
            "handlers": ["console"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "apps": {
            "handlers": ["console"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
    },
}


# ---------------------------------------------------------------------
# Generated media storage
# ---------------------------------------------------------------------

STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "local")

LOCAL_STORAGE_ROOT = os.getenv("LOCAL_STORAGE_ROOT", str(BASE_DIR))
LOCAL_STORAGE_BASE_URL = os.getenv("LOCAL_STORAGE_BASE_URL", "")

S3_ENDPOINT_URL = os.getenv("S3_ENDPOINT_URL", "")
S3_PUBLIC_ENDPOINT_URL = os.getenv("S3_PUBLIC_ENDPOINT_URL", "")
S3_ACCESS_KEY_ID = os.getenv("S3_ACCESS_KEY_ID", "")
S3_SECRET_ACCESS_KEY = os.getenv("S3_SECRET_ACCESS_KEY", "")
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "content-factory")
S3_REGION_NAME = os.getenv("S3_REGION_NAME", "us-east-1")
S3_USE_SSL = os.getenv("S3_USE_SSL", "true").lower() == "true"
S3_PRESIGNED_URL_EXPIRES_SECONDS = int(
    os.getenv("S3_PRESIGNED_URL_EXPIRES_SECONDS", "900")
)

# ---------------------------------------------------------------------
# Media pipeline paths
# ---------------------------------------------------------------------

MEDIA_WORKDIR = os.getenv(
    "MEDIA_WORKDIR",
    "/tmp/content-factory",
)

MEDIA_ASSETS_ROOT = os.getenv(
    "MEDIA_ASSETS_ROOT",
    str(BASE_DIR / "assets" / "media"),
)

MEDIA_BACKGROUND_VIDEO_PATH = os.getenv(
    "MEDIA_BACKGROUND_VIDEO_PATH",
    str(Path(MEDIA_ASSETS_ROOT) / "backgrounds" / "bg.mp4"),
)

MEDIA_INTRO_MUSIC_PATH = os.getenv(
    "MEDIA_INTRO_MUSIC_PATH",
    str(Path(MEDIA_ASSETS_ROOT) / "music" / "intro.mp3"),
)

MEDIA_OUTRO_MUSIC_PATH = os.getenv(
    "MEDIA_OUTRO_MUSIC_PATH",
    str(Path(MEDIA_ASSETS_ROOT) / "music" / "outro.mp3"),
)

MEDIA_BACKGROUND_MUSIC_PATH = os.getenv(
    "MEDIA_BACKGROUND_MUSIC_PATH",
    str(Path(MEDIA_ASSETS_ROOT) / "music" / "background.mp3"),
)

MEDIA_INTRO_VIDEO_PATH = os.getenv(
    "MEDIA_INTRO_VIDEO_PATH",
    str(Path(MEDIA_ASSETS_ROOT) / "backgrounds" / "intro-silent.mp4"),
)