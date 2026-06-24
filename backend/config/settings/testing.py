"""Test settings — fast, in-memory where possible."""
from .base import *  # noqa: F401,F403

DEBUG = False

# Speed: in-memory password hasher
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Celery runs eagerly in tests
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# Disable lockouts during tests
AXES_ENABLED = False

# Use locmem cache
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

# Don't hit external services
AI_ENGINE = {
    **AI_ENGINE,  # noqa: F405
    "GEMINI_API_KEY": "fake-key",
    "PII_REDACTION_ENABLED": False,
}
