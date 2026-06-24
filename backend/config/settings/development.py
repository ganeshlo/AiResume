"""Local development settings."""
from .base import *  # noqa: F401,F403
from .base import INSTALLED_APPS, MIDDLEWARE

DEBUG = True

INSTALLED_APPS += ["debug_toolbar"]
MIDDLEWARE = ["debug_toolbar.middleware.DebugToolbarMiddleware", *MIDDLEWARE]

INTERNAL_IPS = ["127.0.0.1", "localhost"]

# Email -> Mailhog by default
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

# Allow all origins during local UI development
CORS_ALLOW_ALL_ORIGINS = True

# Skip django-axes lockouts to avoid getting locked out while iterating
AXES_ENABLED = False
