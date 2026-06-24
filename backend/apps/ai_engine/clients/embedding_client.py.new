"""Singleton SentenceTransformer client with batch encoding + Redis cache.

Heavy ML imports are deferred until first encode call so Django can
boot without sentence-transformers / torch installed.
"""
from __future__ import annotations

import hashlib
import logging
from functools import lru_cache
from typing import Iterable

from django.conf import settings
from django.core.cache import cache

from ..exceptions import AIServiceUnavailable

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_model():
    """Lazily import sentence-transformers and load the configured model."""
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:  # pragma: no cover
        raise AIServiceUnavailable(
            "sentence-transformers not installed. "
            "Run: pip install sentence-transformers"
        ) from exc
    name = settings.AI_ENGINE["EMBEDDING_MODEL"]
    logger.info("loading embedding model", extra={"model": name})
    return SentenceTransformer(name)


def _cache_key(text: str) -> str:
    h = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return f"emb:{settings.AI_ENGINE['EMBEDDING_MODEL']}:{h}"


def embed_one(text: str, *, use_cache: bool = True) -> list[float]:
    if use_cache:
        if (cached := cache.get(_cache_key(text))) is not None:
            return cached
    vec = get_model().encode(text, normalize_embeddings=True).tolist()
    if use_cache:
        cache.set(_cache_key(text), vec, timeout=86_400)
    return vec


def embed_batch(texts: Iterable[str]) -> list[list[float]]:
    texts = list(texts)
    if not texts:
        return []
    return get_model().encode(
        texts, batch_size=settings.AI_ENGINE["EMBEDDING_BATCH"],
        normalize_embeddings=True, show_progress_bar=False,
    ).tolist()
