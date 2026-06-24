"""
Shared Django settings — extended by development/production/testing.

Twelve-factor: all environment-specific values come from env variables
loaded via django-environ.
"""
from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import environ

# ────────────────────────────────────────────────────────────
# Paths & Environment
# ────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(
    DJANGO_DEBUG=(bool, False),
    DJANGO_ALLOWED_HOSTS=(list, []),
    CORS_ALLOWED_ORIGINS=(list, []),
    CSRF_TRUSTED_ORIGINS=(list, []),
    USE_S3=(bool, False),
    EMAIL_USE_TLS=(bool, False),
)
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = env("DJANGO_DEBUG")
ALLOWED_HOSTS = env("DJANGO_ALLOWED_HOSTS")

# ────────────────────────────────────────────────────────────
# Application registry
# ────────────────────────────────────────────────────────────
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "django_filters",
    "django_extensions",
    "django_celery_beat",
    "django_celery_results",
    "drf_spectacular",
    "storages",
    "axes",
]

LOCAL_APPS = [
    "apps.accounts",
    "apps.students",
    "apps.recruiters",
    "apps.admin_portal",
    "apps.resumes",
    "apps.jobs",
    "apps.applications",
    "apps.matching",
    "apps.notifications",
    "apps.analytics",
    "apps.ai_engine",
    "apps.external_jobs",
    "apps.alerts",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

# ────────────────────────────────────────────────────────────
# Middleware
# ────────────────────────────────────────────────────────────
MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
    "core.middleware.RequestIDMiddleware",
    "core.middleware.AuditLogMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# ────────────────────────────────────────────────────────────
# Database
# ────────────────────────────────────────────────────────────
DATABASES = {
    "default": {
        **env.db_url("DATABASE_URL"),
        "ATOMIC_REQUESTS": False,
        "CONN_MAX_AGE": 60,
        "OPTIONS": {
            "sslmode": env.str("DB_SSLMODE", default="prefer"),
        },
    }
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ────────────────────────────────────────────────────────────
# Auth
# ────────────────────────────────────────────────────────────
AUTH_USER_MODEL = "accounts.User"

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.BCryptSHA256PasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]

# django-axes lockout policy
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=30)
AXES_LOCKOUT_PARAMETERS = ["ip_address", "username"]
AXES_ENABLE_ADMIN = True

# ────────────────────────────────────────────────────────────
# REST Framework + JWT
# ────────────────────────────────────────────────────────────
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_PAGINATION_CLASS": "core.pagination.StandardPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "DEFAULT_THROTTLE_CLASSES": (
        "core.throttling.BurstAnonThrottle",
        "core.throttling.SustainedUserThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "anon": "30/min",
        "user": "120/min",
        "login": "5/min",
        "ai_engine": "20/min",
        "ai_chat": "60/min",
        "resume_upload": "10/hour",
        "external_jobs": "30/min",
    },
    "DEFAULT_RENDERER_CLASSES": (
        "rest_framework.renderers.JSONRenderer",
    ),
    "EXCEPTION_HANDLER": "core.exceptions.custom_exception_handler",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_VERSIONING_CLASS": "rest_framework.versioning.URLPathVersioning",
    "DEFAULT_VERSION": "v1",
    "ALLOWED_VERSIONS": ["v1"],
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=env.int("JWT_ACCESS_TTL_MIN", default=15)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=env.int("JWT_REFRESH_TTL_DAYS", default=7)),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "ALGORITHM": "HS256",
    "SIGNING_KEY": env("JWT_SIGNING_KEY"),
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
    "TOKEN_OBTAIN_SERIALIZER": "apps.accounts.serializers.auth.TokenObtainPairSerializer",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "SmartHire AI API",
    "DESCRIPTION": "AI-Powered Resume Screening & Recruitment Platform",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SCHEMA_PATH_PREFIX": r"/api/v[0-9]+",
}

# ────────────────────────────────────────────────────────────
# Internationalisation
# ────────────────────────────────────────────────────────────
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# ────────────────────────────────────────────────────────────
# Static & Media (S3 in prod, local otherwise)
# ────────────────────────────────────────────────────────────
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

if env.bool("USE_S3"):
    DEFAULT_FILE_STORAGE = "core.storage.SecurePrivateS3Storage"
    AWS_ACCESS_KEY_ID = env("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY = env("AWS_SECRET_ACCESS_KEY")
    AWS_STORAGE_BUCKET_NAME = env("AWS_STORAGE_BUCKET_NAME")
    AWS_S3_ENDPOINT_URL = env("AWS_S3_ENDPOINT_URL", default=None)
    AWS_S3_REGION_NAME = env("AWS_S3_REGION_NAME", default="us-east-1")
    AWS_S3_FILE_OVERWRITE = False
    AWS_DEFAULT_ACL = None
    AWS_S3_OBJECT_PARAMETERS = {"CacheControl": "max-age=86400"}
    AWS_QUERYSTRING_EXPIRE = 3600

# ────────────────────────────────────────────────────────────
# CORS / CSRF
# ────────────────────────────────────────────────────────────
CORS_ALLOWED_ORIGINS = env("CORS_ALLOWED_ORIGINS")
CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS")
CORS_ALLOW_CREDENTIALS = True

# ────────────────────────────────────────────────────────────
# Cache (Redis when available, in-memory fallback otherwise)
#   REDIS_URL is optional so the project can run on a free tier
#   that only provisions a database. When it is unset we fall back
#   to a local-memory cache and run Celery tasks eagerly.
# ────────────────────────────────────────────────────────────
REDIS_URL = env("REDIS_URL", default="")

if REDIS_URL:
    CACHES = {
        "default": {
            "BACKEND": "django_redis.cache.RedisCache",
            "LOCATION": REDIS_URL,
            "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"},
            "KEY_PREFIX": "smarthire",
        }
    }
else:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "smarthire-locmem",
        }
    }

# ────────────────────────────────────────────────────────────
# Celery
#   Falls back to an in-process eager broker when no Redis/broker
#   URL is configured (single-dyno free deployments).
# ────────────────────────────────────────────────────────────
CELERY_BROKER_URL = env("CELERY_BROKER_URL", default=REDIS_URL or "memory://")
CELERY_RESULT_BACKEND = env("CELERY_RESULT_BACKEND", default=REDIS_URL or "cache+memory://")
CELERY_TASK_ALWAYS_EAGER = env.bool("CELERY_TASK_ALWAYS_EAGER", default=not bool(REDIS_URL))
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 60 * 10
CELERY_TASK_SOFT_TIME_LIMIT = 60 * 8
CELERY_TASK_DEFAULT_QUEUE = "default"
CELERY_TASK_ROUTES = {
    "apps.ai_engine.tasks.*":  {"queue": "ai_queue"},
    "apps.resumes.tasks.*":    {"queue": "ai_queue"},
    "apps.matching.tasks.*":   {"queue": "ai_queue"},
}
CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"

# ────────────────────────────────────────────────────────────
# Email
# ────────────────────────────────────────────────────────────
EMAIL_HOST = env("EMAIL_HOST", default="localhost")
EMAIL_PORT = env.int("EMAIL_PORT", default=25)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env("EMAIL_USE_TLS")
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="no-reply@smarthire.ai")

# ────────────────────────────────────────────────────────────
# AI Engine
# ────────────────────────────────────────────────────────────
AI_ENGINE = {
    "GEMINI_API_KEY": env("GEMINI_API_KEY", default=""),
    "GEMINI_MODEL": env("GEMINI_MODEL", default="gemini-1.5-pro"),
    "GEMINI_TIMEOUT_S": 30,
    "GEMINI_MAX_RETRIES": 3,
    "GEMINI_TEMPERATURE": 0.2,
    "EMBEDDING_MODEL": env("EMBEDDING_MODEL", default="all-MiniLM-L6-v2"),
    "EMBEDDING_DIM": 384,
    "EMBEDDING_BATCH": 32,
    "USER_TOKEN_QUOTA": {"daily": 100_000},
    "MATCH_WEIGHTS": {"sem": 0.45, "skl": 0.30, "exp": 0.15, "edu": 0.05, "loc": 0.05},
    "MATCH_TOPK_CANDIDATES": 50,
    "PII_REDACTION_ENABLED": True,
    # When True, AI endpoints return deterministic canned output and the
    # embedding/parser pipelines use lightweight in-process fallbacks.
    # Lets the SPA work end-to-end without paying for Gemini or pulling
    # multi-GB ML models in dev. Auto-enabled when GEMINI_API_KEY is empty.
    "FAKE_MODE": env.bool("AI_FAKE_MODE", default=not bool(env("GEMINI_API_KEY", default=""))),
    # When True, score newly-created applications synchronously (because
    # Celery is usually not running in local dev).
    "EAGER_SCORING": env.bool("AI_EAGER_SCORING", default=True),
}

# ────────────────────────────────────────────────────────────
# Logging (structlog → JSON)
# ────────────────────────────────────────────────────────────
LOG_LEVEL = env("LOG_LEVEL", default="INFO")
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "()": "core.utils.JSONLogFormatter",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json",
        },
    },
    "root": {"handlers": ["console"], "level": LOG_LEVEL},
    "loggers": {
        "django":  {"handlers": ["console"], "level": LOG_LEVEL, "propagate": False},
        "celery":  {"handlers": ["console"], "level": LOG_LEVEL, "propagate": False},
        "apps":    {"handlers": ["console"], "level": LOG_LEVEL, "propagate": False},
        "apps.access": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}

# ────────────────────────────────────────────────────────────
# Security headers (production overrides additionally)
# ────────────────────────────────────────────────────────────
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

# ────────────────────────────────────────────────────────────
# External-jobs aggregator (apps.external_jobs)
#   All keys optional — providers self-disable when missing.
# ────────────────────────────────────────────────────────────
EXTERNAL_JOBS_ADZUNA_APP_ID  = env("EXTERNAL_JOBS_ADZUNA_APP_ID",  default="")
EXTERNAL_JOBS_ADZUNA_APP_KEY = env("EXTERNAL_JOBS_ADZUNA_APP_KEY", default="")
EXTERNAL_JOBS_RAPIDAPI_KEY   = env("EXTERNAL_JOBS_RAPIDAPI_KEY",   default="")
EXTERNAL_JOBS_THEMUSE_API_KEY = env("EXTERNAL_JOBS_THEMUSE_API_KEY", default="")
