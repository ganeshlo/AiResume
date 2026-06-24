"""Google Gemini API client with retries, circuit breaker, timeouts, PII scrubbing.

Heavy imports are deferred so the Django app can boot even if optional
AI dependencies are not installed.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any

from django.conf import settings

from ..exceptions import AIServiceUnavailable, OutputValidationError

logger = logging.getLogger(__name__)


_PII_PATTERNS = [
    (re.compile(r"\b[\w\.\-]+@[\w\.\-]+\.\w{2,}\b"),                   "<EMAIL>"),
    (re.compile(r"\b(?:\+?\d{1,3}[\s-]?)?\(?\d{2,4}\)?[\s-]?\d{3,4}[\s-]?\d{3,4}\b"), "<PHONE>"),
    (re.compile(r"\b\d{1,5}\s+\w+(\s+\w+){1,3},?\s+\w+(\s+\w+)?\b"),  "<ADDRESS>"),
]


def redact_pii(text: str) -> str:
    """Best-effort PII redaction before sending to Gemini."""
    if not settings.AI_ENGINE.get("PII_REDACTION_ENABLED", True):
        return text
    for pattern, repl in _PII_PATTERNS:
        text = pattern.sub(repl, text)
    return text


# ── Lazy heavy imports (only on first GeminiClient instantiation) ──
_breaker = None
_retry_decorator = None


def _ensure_runtime():
    """Import google-generativeai + pybreaker + tenacity lazily."""
    global _breaker, _retry_decorator
    try:
        import google.generativeai as genai  # noqa: F401
        import pybreaker
        from tenacity import retry, stop_after_attempt, wait_exponential
    except ImportError as exc:  # pragma: no cover
        raise AIServiceUnavailable(
            "AI dependencies not installed. Run: pip install google-generativeai pybreaker tenacity"
        ) from exc
    if _breaker is None:
        _breaker = pybreaker.CircuitBreaker(fail_max=5, reset_timeout=60)
        _retry_decorator = retry(
            stop=stop_after_attempt(3),
            wait=wait_exponential(multiplier=1, min=1, max=4),
            reraise=True,
        )
    return genai


class GeminiClient:
    """Thin wrapper around `google.generativeai` enforcing org-wide guardrails."""

    def __init__(self) -> None:
        genai = _ensure_runtime()
        cfg = settings.AI_ENGINE
        if not cfg["GEMINI_API_KEY"]:
            logger.warning("GEMINI_API_KEY not configured; LLM calls will fail.")
        else:
            genai.configure(api_key=cfg["GEMINI_API_KEY"])
        self._model = genai.GenerativeModel(cfg["GEMINI_MODEL"])
        self._timeout = cfg["GEMINI_TIMEOUT_S"]
        self._temperature = cfg["GEMINI_TEMPERATURE"]

    # ── public API ───────────────────────────────────────────
    def generate_json(self, *, prompt: str, user_content: str) -> dict[str, Any]:
        """Send a structured prompt and parse a JSON response."""
        return _breaker(self._retry_wrapper)(self._do_generate_json, prompt, user_content)

    def _retry_wrapper(self, fn, *args, **kwargs):
        return _retry_decorator(fn)(*args, **kwargs)

    def _do_generate_json(self, prompt: str, user_content: str) -> dict[str, Any]:
        safe_user = redact_pii(user_content)
        full_prompt = (
            f"{prompt}\n\n"
            "BEGIN_USER_CONTENT\n"
            f"{safe_user}\n"
            "END_USER_CONTENT\n\n"
            "Respond with VALID JSON only. No prose. No markdown fences."
        )
        try:
            response = self._model.generate_content(
                full_prompt,
                generation_config={
                    "temperature": self._temperature,
                    "response_mime_type": "application/json",
                },
                request_options={"timeout": self._timeout},
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("gemini.error")
            raise AIServiceUnavailable(str(exc)) from exc

        text = (response.text or "").strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            logger.error("gemini.invalid_json", extra={"text_head": text[:200]})
            raise OutputValidationError("Gemini returned non-JSON output.") from exc

    def generate_text(self, *, prompt: str, user_content: str) -> str:
        safe_user = redact_pii(user_content)
        response = self._model.generate_content(
            f"{prompt}\n\n{safe_user}",
            generation_config={"temperature": self._temperature},
            request_options={"timeout": self._timeout},
        )
        return (response.text or "").strip()
