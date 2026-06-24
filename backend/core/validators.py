"""Reusable validators.

The `validate_resume_magic_bytes` validator uses libmagic via `python-magic`
to verify the *true* MIME type of an uploaded file. On developer machines
where libmagic is not installed, we soft-skip the check and emit a warning
instead of crashing the upload — extension + size validators still apply.
"""
from __future__ import annotations

import logging

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator

logger = logging.getLogger(__name__)

try:
    import magic  # type: ignore
    _LIBMAGIC_AVAILABLE = True
except Exception:  # noqa: BLE001 — also catches OSError when libmagic.so is missing
    magic = None  # type: ignore[assignment]
    _LIBMAGIC_AVAILABLE = False
    logger.warning(
        "libmagic / python-magic not available — resume MIME validation will be skipped. "
        "Install with: brew install libmagic (mac) or apt install libmagic1 (linux).",
    )


ALLOWED_RESUME_MIME = {
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}

MAX_RESUME_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


resume_extension_validator = FileExtensionValidator(allowed_extensions=["pdf", "doc", "docx"])


def validate_resume_magic_bytes(file) -> None:
    """Validate true MIME using libmagic (defence against forged extensions)."""
    if not _LIBMAGIC_AVAILABLE:
        return  # soft-fail in dev
    head = file.read(2048)
    file.seek(0)
    mime = magic.from_buffer(head, mime=True)  # type: ignore[union-attr]
    if mime not in ALLOWED_RESUME_MIME:
        raise ValidationError(f"Unsupported file type: {mime}")


def validate_resume_size(file) -> None:
    if file.size > MAX_RESUME_SIZE_BYTES:
        raise ValidationError(f"File exceeds {MAX_RESUME_SIZE_BYTES // (1024 * 1024)} MB limit.")
