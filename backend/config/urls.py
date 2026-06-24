"""Root URL configuration — versioned API + admin + docs + health."""
from __future__ import annotations

from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

from core.views import health, readiness

# ── API v1 ───────────────────────────────────────────────────
api_v1_patterns = [
    path("auth/",           include("apps.accounts.urls")),
    path("students/",       include("apps.students.urls")),
    path("recruiters/",     include("apps.recruiters.urls")),
    path("companies/",      include(("apps.recruiters.company_urls", "companies"))),
    path("admin/",          include("apps.admin_portal.urls")),
    path("jobs/",           include("apps.jobs.urls")),
    path("resumes/",        include("apps.resumes.urls")),
    path("applications/",   include("apps.applications.urls")),
    path("matches/",        include("apps.matching.urls")),
    path("notifications/",  include("apps.notifications.urls")),
    path("analytics/",      include("apps.analytics.urls")),
    path("ai/",             include("apps.ai_engine.urls")),
    path("external-jobs/",  include("apps.external_jobs.urls")),
    path("",                include("apps.alerts.urls")),
]

urlpatterns = [
    # Django admin
    path("admin/", admin.site.urls),

    # API v1
    path("api/v1/", include((api_v1_patterns, "v1"))),

    # Schema + docs
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),

    # Health / readiness probes
    path("health/", health, name="health"),
    path("ready/",  readiness, name="readiness"),
]

if settings.DEBUG:
    from django.conf.urls.static import static
    import debug_toolbar
    urlpatterns += [path("__debug__/", include(debug_toolbar.urls))]
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
elif getattr(settings, "SERVE_MEDIA_FILES", False):
    # Free single-service deploys without S3/R2: let Django serve uploaded
    # media (avatars, résumés). Fine for demos; use object storage for scale.
    from django.urls import re_path
    from django.views.static import serve as _serve

    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", _serve,
                {"document_root": settings.MEDIA_ROOT}),
    ]
