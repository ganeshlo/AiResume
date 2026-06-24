"""Remotive — completely free, no API key, remote-only listings.
Docs: https://remotive.com/api-documentation
"""
from __future__ import annotations

from datetime import datetime, timezone

from ..schemas import NormalizedJob
from .base import Provider, SearchQuery

_TYPE_MAP = {
    "full_time":     "FULL_TIME",
    "part_time":     "PART_TIME",
    "contract":      "CONTRACT",
    "freelance":     "CONTRACT",
    "internship":    "INTERNSHIP",
    "apprenticeship":"APPRENTICESHIP",
    "temporary":     "TEMPORARY",
}


class RemotiveProvider(Provider):
    source       = "remotive"
    source_label = "Remotive"

    URL = "https://remotive.com/api/remote-jobs"

    def fetch(self, q: SearchQuery) -> list[NormalizedJob]:
        # Remotive caps at limit=100; ask for as many as we can.
        params: dict[str, str | int] = {"limit": min(max(q.limit * 2, 50), 100)}
        if q.q:
            params["search"] = q.q
        data = self._get(self.URL, params=params)
        if not isinstance(data, dict):
            return []

        out: list[NormalizedJob] = []
        for j in data.get("jobs", []):
            try:
                posted = datetime.fromisoformat(j["publication_date"].replace("Z", "+00:00"))
            except (KeyError, ValueError):
                posted = datetime.now(timezone.utc)
            if posted.tzinfo is None:
                posted = posted.replace(tzinfo=timezone.utc)

            etype = _TYPE_MAP.get((j.get("job_type") or "").lower())
            location = j.get("candidate_required_location") or "Remote"

            out.append(NormalizedJob(
                id=NormalizedJob.make_id(self.source, j["id"]),
                source=self.source,
                source_label=self.source_label,
                title=j.get("title", ""),
                company=j.get("company_name", ""),
                company_logo=j.get("company_logo") or None,
                location=location,
                is_remote=True,
                country=None,
                employment_type=etype,
                experience_level=None,
                description_html=j.get("description", ""),
                tags=list(j.get("tags") or []),
                salary_min=None, salary_max=None, salary_currency=None,
                posted_at=posted,
                apply_url=j.get("url", ""),
            ))
        return out
