"""spaCy NLP client — skill extraction + entity recognition.

Heavy spaCy import is deferred until first call.
"""
from __future__ import annotations

import logging
from functools import lru_cache

from django.conf import settings

from ..exceptions import AIServiceUnavailable

logger = logging.getLogger(__name__)


_SPACY_MODEL = "en_core_web_sm"  # small model for local dev; production uses _lg


@lru_cache(maxsize=1)
def get_nlp():
    """Lazily import spaCy and load the configured model."""
    try:
        import spacy
    except ImportError as exc:  # pragma: no cover
        raise AIServiceUnavailable(
            "spaCy not installed. Run: pip install spacy && python -m spacy download en_core_web_sm"
        ) from exc

    model_name = getattr(settings, "SPACY_MODEL", _SPACY_MODEL)
    logger.info("loading spaCy model", extra={"model": model_name})
    try:
        return spacy.load(model_name)
    except OSError as exc:
        raise AIServiceUnavailable(
            f"spaCy model '{model_name}' not downloaded. "
            f"Run: python -m spacy download {model_name}"
        ) from exc


# Coarse skill keyword list — augmented at runtime via the skills taxonomy table.
_BASE_SKILLS = {
    "python", "django", "drf", "fastapi", "flask", "react", "redux", "typescript",
    "javascript", "node.js", "postgresql", "mysql", "mongodb", "redis", "docker",
    "kubernetes", "aws", "gcp", "azure", "terraform", "spacy", "pytorch",
    "tensorflow", "scikit-learn", "pandas", "numpy", "sql", "graphql",
    "celery", "rabbitmq", "kafka", "git", "ci/cd", "linux",
}


def extract_skills(text: str) -> list[str]:
    nlp = get_nlp()
    doc = nlp(text.lower())
    tokens = {t.text for t in doc} | {chunk.text for chunk in doc.noun_chunks}
    return sorted({s for s in _BASE_SKILLS if s in tokens})


def extract_entities(text: str) -> dict[str, list[str]]:
    nlp = get_nlp()
    doc = nlp(text)
    out: dict[str, list[str]] = {}
    for ent in doc.ents:
        out.setdefault(ent.label_, []).append(ent.text)
    return out
