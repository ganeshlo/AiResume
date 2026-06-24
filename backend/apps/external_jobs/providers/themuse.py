"""The Muse — free tier, no API key strictly required (key bumps rate-limit).
Docs: https://www.themuse.com/developers/api/v2
"""
from __future__ import annotations

from datetime import datetime, timezone

from django.conf import settings

from ..schemas import NormalizedJob
from ._match import any_term_matches
from .base import Provider, SearchQuery

# Map Muse "level" strings → our EXPERIENCE_LEVELS tokens.
_LEVEL_MAP = {
    "entry level":         "ENTRY",
    "mid level":           "MID",
    "senior level":        "SENIOR",
    "internship":          "ENTRY",
    "management":          "LEAD",
}


class TheMuseProvider(Provider):
    source       = "themuse"
    source_label = "The Muse"

    URL = "https://www.themuse.com/api/public/jobs"

    @property
    def enabled(self) -> bool:
        return True   # always enabled — key is optional

    def fetch(self, q: SearchQuery) -> list[NormalizedJob]:
        params: dict[str, str | int] = {"page": 0, "descending": "true"}
        # Muse's `category` is a strict enum (Engineering / Design / Data Science / …).
        # Passing arbitrary text yields 0 hits — so DON'T pass it. We filter
        # client-side by title/description match instead.
        if q.location:
            params["location"] = q.location
        elif q.remote_only:
            params["location"] = "Flexible / Remote"
        key = getattr(settings, "EXTERNAL_JOBS_THEMUSE_API_KEY", "")
        if key:
            params["api_key"] = key

        data = self._get(self.URL, params=params)
        if not isinstance(data, dict):
            return []

        ql = q.q.lower().strip() if q.q else ""
        out: list[NormalizedJob] = []
        for j in data.get("results", []):
            company = (j.get("company") or {}).get("name", "")
            locations = j.get("locations") or []
            location = ", ".join(l.get("name", "") for l in locations) or "Remote"
            is_remote = any("remote" in (l.get("name") or "").lower() for l in locations)

            title = j.get("name", "")
            categories_str = " ".join(c.get("name", "") for c in (j.get("categories") or []))
            # Client-side keyword filter — Muse's category param is too strict.
            if ql and not any_term_matches(
                f"{title} {j.get('contents') or ''} {categories_str}", ql
            ):
                continue

            try:
                posted = datetime.fromisoformat(j["publication_date"].replace("Z", "+00:00"))
            except (KeyError, ValueError):
                posted = datetime.now(timezone.utc)

            level_name = ((j.get("levels") or [{}])[0]).get("name", "").lower()
            xp = _LEVEL_MAP.get(level_name)
            etype = "INTERNSHIP" if level_name == "internship" else None

            refs = j.get("refs") or {}
            out.append(NormalizedJob(
                id=NormalizedJob.make_id(self.source, j.get("id")),
                source=self.source,
                source_label=self.source_label,
                title=title,
                company=company,
                company_logo=None,
                location=location,
                is_remote=is_remote,
                country=None,
                employment_type=etype,
                experience_level=xp,
                description_html=j.get("contents") or "",
                tags=[c.get("name", "") for c in (j.get("categories") or [])],
                salary_min=None, salary_max=None, salary_currency=None,
                posted_at=posted,
                apply_url=refs.get("landing_page", ""),
            ))
        return out
