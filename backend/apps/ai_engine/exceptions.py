"""AI engine specific exceptions."""
from __future__ import annotations


class AIEngineError(Exception):
    """Base exception for the AI engine."""


class AIServiceUnavailable(AIEngineError):
    """The downstream AI provider (Gemini, ST) is unreachable or failed."""


class PromptInjectionDetected(AIEngineError):
    """User input contained suspected prompt-injection content."""


class OutputValidationError(AIEngineError):
    """LLM returned an output that failed schema validation."""
