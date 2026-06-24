"""Provider base class + search-query dataclass."""
from __future__ import annotations

import dataclasses
import logging
from abc import ABC, abstractmethod

import requests

from ..schemas import NormalizedJob

log = logging.getLogger(__name__)


@dataclasses.dataclass(slots=True)
class SearchQuery:
    """User-facing search input. All fields optional."""
    q:                str  = ""              # free-text e.g. "software developer"
    location:         str  = ""              # free-text e.g. "Bengaluru" / "Remote"
    country:          str  = ""              # ISO-2 e.g. "IN", "US", "GB"
    employment_type:  str  = ""              # FULL_TIME | PART_TIME | INTERNSHIP | …
    experience_level: str  = ""              # ENTRY | JUNIOR | MID | SENIOR | LEAD
    remote_only:      bool = False
    max_days_old:     int  = 15              # freshness cap; default = 15 days
    limit:            int  = 50              # per-provider cap


class Provider(ABC):
    """Subclasses fetch from one upstream API and return NormalizedJob objects."""
    source:        str   = "abstract"
    source_label:  str   = "Abstract"
    category:      str   = "aggregator"     # "aggregator" (Remotive/Adzuna/…) | "company" (direct ATS)
    timeout_sec:   float = 8.0

    @property
    def enabled(self) -> bool:
        """A provider may self-disable if missing config (e.g. no API key)."""
        return True

    @abstractmethod
    def fetch(self, q: SearchQuery) -> list[NormalizedJob]: ...

    # ── helpers ────────────────────────────────────────────────
    def _get(self, url: str, *, params: dict | None = None,
             headers: dict | None = None) -> dict | list | None:
        """Tolerant HTTP GET. Returns None on failure (caller skips this provider)."""
        try:
            r = requests.get(url, params=params, headers=headers, timeout=self.timeout_sec)
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError) as exc:
            log.warning("[%s] request failed: %s", self.source, exc)
            return None
