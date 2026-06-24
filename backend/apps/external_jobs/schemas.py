"""Normalized job schema shared by every provider.

A plain dataclass — no Django model needed because external listings
are *not* persisted (they're served live from cache).
"""
from __future__ import annotations

import dataclasses
import hashlib
from datetime import datetime
from typing import Any


# Canonical employment-type tokens used by the SPA filters.
EMPLOYMENT_TYPES = ("FULL_TIME", "PART_TIME", "CONTRACT", "INTERNSHIP", "APPRENTICESHIP", "TEMPORARY")

# Canonical experience-level tokens.
EXPERIENCE_LEVELS = ("ENTRY", "JUNIOR", "MID", "SENIOR", "LEAD", "EXECUTIVE")


@dataclasses.dataclass(slots=True)
class NormalizedJob:
    """One unified job posting from any provider."""
    id:               str                 # provider-prefixed stable id (e.g. "remotive:1234")
    source:           str                 # "remotive" | "arbeitnow" | "themuse" | "adzuna" | "jsearch"
    source_label:     str                 # human-readable e.g. "Remotive"
    title:            str
    company:          str
    company_logo:     str | None
    location:         str                 # free-text, "Remote" | "Bengaluru, IN" | …
    is_remote:        bool
    country:          str | None
    employment_type:  str | None          # one of EMPLOYMENT_TYPES (or None)
    experience_level: str | None          # one of EXPERIENCE_LEVELS (or None)
    description_html: str                 # already-sanitized HTML/markdown
    tags:             list[str]
    salary_min:       float | None
    salary_max:       float | None
    salary_currency:  str | None
    posted_at:        datetime            # tz-aware UTC
    apply_url:        str                 # external link the SPA opens in new tab

    def to_dict(self) -> dict[str, Any]:
        d = dataclasses.asdict(self)
        d["posted_at"] = self.posted_at.isoformat()
        return d

    @staticmethod
    def make_id(source: str, raw_id: str | int) -> str:
        """Build a stable composite ID across providers."""
        return f"{source}:{raw_id}"

    @staticmethod
    def dedup_key(title: str, company: str, location: str) -> str:
        """Used to collapse duplicate postings across providers."""
        norm = f"{title.strip().lower()}|{company.strip().lower()}|{(location or '').strip().lower()}"
        return hashlib.sha1(norm.encode("utf-8")).hexdigest()
