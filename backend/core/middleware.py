"""Custom middleware: request-id propagation + audit logging."""
from __future__ import annotations

import time
import uuid
from typing import Callable

from django.utils.deprecation import MiddlewareMixin


class RequestIDMiddleware(MiddlewareMixin):
    """Attach a UUID4 to every request; echo via X-Request-ID response header."""

    HEADER_IN = "HTTP_X_REQUEST_ID"
    HEADER_OUT = "X-Request-ID"

    def process_request(self, request):
        request.request_id = request.META.get(self.HEADER_IN) or str(uuid.uuid4())
        request._start_ts = time.perf_counter()

    def process_response(self, request, response):
        rid = getattr(request, "request_id", None)
        if rid:
            response[self.HEADER_OUT] = rid
        return response


class AuditLogMiddleware:
    """Emit a structured access log line for every request."""

    def __init__(self, get_response: Callable):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        import logging
        logging.getLogger("apps.access").info(
            "request",
            extra={
                "request_id": getattr(request, "request_id", None),
                "method": request.method,
                "path": request.path,
                "status": response.status_code,
                "user_id": str(getattr(request.user, "id", "")) if hasattr(request, "user") else "",
                "latency_ms": int((time.perf_counter() - getattr(request, "_start_ts", time.perf_counter())) * 1000),
                "ip": request.META.get("REMOTE_ADDR"),
            },
        )
        return response
