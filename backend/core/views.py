"""Health and readiness probe endpoints."""
from __future__ import annotations

from django.db import connections
from django.db.utils import OperationalError
from django.http import JsonResponse
from django.views.decorators.http import require_GET


@require_GET
def health(request):
    """Liveness probe — process is up."""
    return JsonResponse({"status": "ok"})


@require_GET
def readiness(request):
    """Readiness probe — dependencies (DB, Redis) are reachable."""
    checks: dict[str, str] = {}

    # DB
    try:
        connections["default"].cursor().execute("SELECT 1")
        checks["database"] = "ok"
    except OperationalError as exc:
        checks["database"] = f"error: {exc}"

    # Cache (Redis)
    try:
        from django.core.cache import cache
        cache.set("readiness", "1", timeout=5)
        cache.get("readiness")
        checks["cache"] = "ok"
    except Exception as exc:  # noqa: BLE001
        checks["cache"] = f"error: {exc}"

    healthy = all(v == "ok" for v in checks.values())
    return JsonResponse({"status": "ok" if healthy else "degraded", "checks": checks},
                        status=200 if healthy else 503)
