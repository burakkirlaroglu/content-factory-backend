# config/settings/test.py

from .base import *


DEBUG = False

SECRET_KEY = "test-secret-key"

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"


# Testlerde throttle yüzünden kırılganlık olmasın.
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_THROTTLE_RATES": {
        "auth_login": "10000/min",
        "read": "10000/min",
        "generation": "10000/min",
        "expensive_generation": "10000/min",
        "admin_action": "10000/min",
        "devtools": "10000/min",
    },
}


# Testlerde Celery tasklar eager çalışsın istersen açılabilir.
# Şimdilik mevcut test düzenini bozmasın diye False bırakıyorum.
CELERY_TASK_ALWAYS_EAGER = False
CELERY_TASK_EAGER_PROPAGATES = True


# Docker test ortamında PostgreSQL kullanılmaya devam eder.
# İstersen ileride SQLite test DB’ye çekebiliriz ama bu projede Postgres
# davranışını görmek daha doğru.
DATABASES["default"]["NAME"] = os.getenv(
    "POSTGRES_TEST_DB",
    os.getenv("POSTGRES_DB", "content_factory_test"),
)