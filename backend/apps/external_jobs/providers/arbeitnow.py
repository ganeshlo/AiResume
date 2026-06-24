"""Arbeitnow — free, no API key, EU-focused listings.
Docs: https://documenter.getpostman.com/view/18545278/UVJbJdKh
"""
from __future__ import annotations

from datetime import datetime, timezone

from ..schemas import NormalizedJob
from ._match import any_term_matches
from .base import Provider, SearchQuery


class ArbeitnowProvider(Provider):
    source       = "arbeitnow"
    source_label = "Arbeitnow"

    URL = "https://www.arbeitnow.com/api/job-board-api"

    def fetch(self, q: SearchQuery) -> list[NormalizedJob]:
        data = self._get(self.URL)
        if not isinstance(data, dict):
            return []

        out: list[NormalizedJob] = []
        loc_l = q.location.lower().strip() if q.location else ""

        for j in data.get("data", []):
            # Client-side filtering since the API has no query params.
            title = j.get("title", "")
            company = j.get("company_name", "")
            location = j.get("location", "") or "Remote"
            tags = list(j.get("tags") or [])

            haystack = f"{title} {j.get('description') or ''} {' '.join(tags)}"
            if q.q and not any_term_matches(haystack, q.q):
                continue
            if loc_l and loc_l not in location.lower():
                continue
            if q.remote_only and not j.get("remote"):
                continue

            created_ts = j.get("created_at") or 0
            try:
                posted = datetime.fromtimestamp(int(created_ts), tz=timezone.utc)
            except (TypeError, ValueError):
                posted = datetime.now(timezone.utc)

            etype = None
            job_types = [t.lower() for t in (j.get("job_types") or [])]
            if "full_time" in job_types:    etype = "FULL_TIME"
            elif "part_time" in job_types:  etype = "PART_TIME"
            elif "internship" in job_types: etype = "INTERNSHIP"
            elif "contract" in job_types:   etype = "CONTRACT"

            out.append(NormalizedJob(
                id=NormalizedJob.make_id(self.source, j.get("slug") or title),
                source=self.source,
                source_label=self.source_label,
                title=title,
                company=company,
                company_logo=None,
                location=location,
                is_remote=bool(j.get("remote")),
                country=None,
                employment_type=etype,
                experience_level=None,
                description_html=j.get("description") or "",
                tags=tags,
                salary_min=None, salary_max=None, salary_currency=None,
                posted_at=posted,
                apply_url=j.get("url", ""),
            ))
            if len(out) >= q.limit:
                break
        return out
