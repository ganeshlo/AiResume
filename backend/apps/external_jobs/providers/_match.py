"""Shared keyword-match utility for client-side filtering inside providers
that don't have proper search APIs.

`any_term_matches("Senior Python Developer", "software developer")` → True
(any token of the query appears in the haystack).

`all_terms_match("Senior Python Developer", "python developer")` → True
(every meaningful token of the query appears in the haystack).
"""
from __future__ import annotations

import re

_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9+#.]+")

# Generic stopwords that shouldn't gate the AND match.
_STOPWORDS = {
    "a", "an", "and", "the", "of", "for", "in", "to", "on", "at",
    "with", "or", "is", "are", "be", "as", "by", "from",
}


def tokens(text: str) -> set[str]:
    return {t.lower() for t in _TOKEN_RE.findall(text or "") if len(t) >= 2}


def _meaningful(qtok: set[str]) -> set[str]:
    """Strip stopwords; if everything was a stopword, keep them all."""
    filtered = qtok - _STOPWORDS
    return filtered if filtered else qtok


def any_term_matches(haystack: str, query: str) -> bool:
    """True if at least one non-trivial word of `query` appears in `haystack`."""
    if not query:
        return True
    q_tokens = _meaningful(tokens(query))
    if not q_tokens:
        return True
    return bool(q_tokens & tokens(haystack))


def all_terms_match(haystack: str, query: str) -> bool:
    """True only if EVERY meaningful word of `query` appears in `haystack`."""
    if not query:
        return True
    q_tokens = _meaningful(tokens(query))
    if not q_tokens:
        return True
    return q_tokens.issubset(tokens(haystack))
