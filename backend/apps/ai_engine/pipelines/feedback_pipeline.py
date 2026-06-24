"""LLM-driven resume feedback pipeline."""
from __future__ import annotations

import logging
from pathlib import Path

from apps.resumes.models import ParsedResume

from ..clients.gemini_client import GeminiClient

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "resume_feedback.md"


def generate_feedback(*, resume_id: str, target_role: str | None = None) -> dict:
    parsed = ParsedResume.objects.select_related("resume").get(resume_id=resume_id)

    prompt = PROMPT_PATH.read_text(encoding="utf-8")
    if target_role:
        prompt = f"{prompt}\n\nTARGET ROLE: {target_role}"

    user_content = _serialise_parsed(parsed)
    result = GeminiClient().generate_json(prompt=prompt, user_content=user_content)
    # TODO: validate against schemas/feedback.py (Pydantic)
    return result


def _serialise_parsed(parsed: ParsedResume) -> str:
    return (
        f"# Sections\n{parsed.sections}\n\n"
        f"# Extracted Skills\n{', '.join(parsed.extracted_skills)}"
    )
