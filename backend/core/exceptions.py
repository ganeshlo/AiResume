"""Standard exception envelope (see docs/04-api-architecture.md)."""
from __future__ import annotations

import logging
import uuid
from typing import Any

from django.core.exceptions import PermissionDenied
from django.http import Http404
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


CODE_MAP = {
    status.HTTP_400_BAD_REQUEST:           "VALIDATION_ERROR",
    status.HTTP_401_UNAUTHORIZED:          "UNAUTHENTICATED",
    status.HTTP_403_FORBIDDEN:             "PERMISSION_DENIED",
    status.HTTP_404_NOT_FOUND:             "NOT_FOUND",
    status.HTTP_409_CONFLICT:              "CONFLICT",
    status.HTTP_422_UNPROCESSABLE_ENTITY:  "UNPROCESSABLE",
    status.HTTP_429_TOO_MANY_REQUESTS:     "RATE_LIMITED",
    status.HTTP_500_INTERNAL_SERVER_ERROR: "INTERNAL_ERROR",
    status.HTTP_503_SERVICE_UNAVAILABLE:   "AI_SERVICE_UNAVAILABLE",
}


class DomainError(exceptions.APIException):
    """Base class for raise-able domain errors."""
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Domain rule violated."
    default_code = "domain_error"


class ConflictError(DomainError):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Resource conflict."
    default_code = "conflict"


class AIServiceUnavailable(DomainError):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "AI service is temporarily unavailable."
    default_code = "ai_service_unavailable"


def _flatten_details(detail: Any) -> list[dict[str, str]]:
    """Convert DRF validation detail into a list of {field, message} dicts."""
    out: list[dict[str, str]] = []
    if isinstance(detail, dict):
        for field, msgs in detail.items():
            if isinstance(msgs, (list, tuple)):
                out.extend({"field": field, "message": str(m)} for m in msgs)
            else:
                out.append({"field": field, "message": str(msgs)})
    elif isinstance(detail, (list, tuple)):
        out.extend({"field": "_", "message": str(m)} for m in detail)
    else:
        out.append({"field": "_", "message": str(detail)})
    return out


def custom_exception_handler(exc: Exception, context: dict) -> Response | None:
    # Map Django built-ins to DRF
    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    elif isinstance(exc, PermissionDenied):
        exc = exceptions.PermissionDenied()

    response = exception_handler(exc, context)
    request = context.get("request")
    request_id = getattr(request, "request_id", str(uuid.uuid4())) if request else str(uuid.uuid4())

    if response is None:
        logger.exception("Unhandled exception", extra={"request_id": request_id})
        return Response(
            {
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An unexpected error occurred.",
                    "details": [],
                },
                "meta": {"request_id": request_id},
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    code = CODE_MAP.get(response.status_code, "ERROR")
    message = (
        exc.default_detail if isinstance(exc, exceptions.APIException) and not exc.detail
        else (str(exc.detail) if isinstance(exc.detail, str) else "Request failed.")
    )

    response.data = {
        "error": {
            "code": code,
            "message": str(message),
            "details": _flatten_details(getattr(exc, "detail", [])),
        },
        "meta": {"request_id": request_id},
    }
    return response
