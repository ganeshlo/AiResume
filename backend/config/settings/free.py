"""
Free-tier production settings (Render / Koyeb / Fly + Neon/Supabase + Vercel).

Goals:
  * Boot with ONLY a Postgres database — Redis, S3 and SMTP are all optional.
  * No paid services: email goes to the console, AI runs in FAKE_MODE.
  * HTTPS-aware behind a platform proxy (Render/Koyeb terminate TLS).

Activate with:  DJANGO_SETTINGS_MODULE=config.settings.free
"""
from __future__ import annotations

from .base import *  # noqa: F401,F403
from .base import env, MIDDLEWARE, REDIS_URL

DEBUG = False

# ─── Hosts / origins ─────────────────────────────────────────
# Sensible defaults so a first deploy works even before you set these.
ALLOWED_HOSTS = env.list(
    "DJANGO_ALLOWED_HOSTS",
    default=[".onrender.com", ".koyeb.app", ".fly.dev", "localhost", "127.0.0.1"],
)

# Explicit cross-origin frontend(s). Vercel preview/prod hosts are matched by
# regex so you don't have to redeploy the API for every new preview URL.
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])
CORS_ALLOWED_ORIGIN_REGEXES = [
    r"^https://.*\.vercel\.app$",
    r"^https://.*\.netlify\.app$",
    r"^https://.*\.pages\.dev$",
]
CORS_ALLOW_CREDENTIALS = True

CSRF_TRUSTED_ORIGINS = env.list(
    "CSRF_TRUSTED_ORIGINS",
    default=["https://*.onrender.com", "https://*.vercel.app",
             "https://*.netlify.app", "https://*.pages.dev"],
)

# ─── HTTPS / proxy ───────────────────────────────────────────
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# Toggle off only if your platform health-check hits the app over plain HTTP.
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=3600)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = False

# ─── Static (WhiteNoise) + media (S3/R2 if configured, else local) ──
def _insert_whitenoise(middleware: list[str]) -> list[str]:
    """Insert WhiteNoise immediately after SecurityMiddleware, preserving
    the rest of the order (CORS stays first)."""
    out: list[str] = []
    for m in middleware:
        out.append(m)
        if m == "django.middleware.security.SecurityMiddleware":
            out.append("whitenoise.middleware.WhiteNoiseMiddleware")
    return out


try:
    import whitenoise  # noqa: F401

    _HAS_WHITENOISE = True
except ImportError:  # local runs without the free-tier extras
    _HAS_WHITENOISE = False

if _HAS_WHITENOISE:
    MIDDLEWARE = _insert_whitenoise(MIDDLEWARE)
    _staticfiles_backend = "whitenoise.storage.CompressedManifestStaticFilesStorage"
else:
    _staticfiles_backend = "django.contrib.staticfiles.storage.StaticFilesStorage"

USE_S3 = env.bool("USE_S3", default=False)
_default_storage = (
    "core.storage.SecurePrivateS3Storage"
    if USE_S3
    else "django.core.files.storage.FileSystemStorage"
)
STORAGES = {
    "default": {"BACKEND": _default_storage},
    "staticfiles": {"BACKEND": _staticfiles_backend},
}

# When NOT using object storage, let Django serve uploaded media on the same
# dyno (see config/urls.py). Ephemeral on free hosts — fine for a demo.
SERVE_MEDIA_FILES = not USE_S3

# ─── Email → console (no paid SMTP needed) ───────────────────
EMAIL_BACKEND = env(
    "EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend"
)

# ─── Sentry (optional) ───────────────────────────────────────
SENTRY_DSN = env("SENTRY_DSN", default="")
if SENTRY_DSN:
    import sentry_sdk
    from sentry_sdk.integrations.django import DjangoIntegration

    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[DjangoIntegration()],
        traces_sample_rate=0.1,
        send_default_pii=False,
        environment=env("ENVIRONMENT", default="free"),
    )

# Redis is optional here; base.py already falls back to LocMem + eager Celery
# when REDIS_URL is unset.
_ = REDIS_URL  # noqa: F841  (documents the optional dependency)
