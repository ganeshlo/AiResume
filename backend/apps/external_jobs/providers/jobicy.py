"""Jobicy — free, no key, ~100 fresh remote jobs per call.
Docs: https://jobicy.com/jobs-rss-feed (JSON: /api/v2/remote-jobs)
"""
from __future__ import annotations

from datetime import datetime, timezone

from ..schemas import NormalizedJob
from ._match import any_term_matches
from .base import Provider, SearchQuery

_TYPE_MAP = {
    "full-time":    "FULL_TIME",
    "part-time":    "PART_TIME",
    "contract":     "CONTRACT",
    "internship":   "INTERNSHIP",
    "temporary":    "TEMPORARY",
}
_LEVEL_MAP = {
    "junior":      "JUNIOR",
    "mid":         "MID",
    "mid-level":   "MID",
    "senior":      "SENIOR",
    "lead":        "LEAD",
    "executive":   "EXECUTIVE",
    "entry-level": "ENTRY",
    "entry":       "ENTRY",
}


class JobicyProvider(Provider):
    source       = "jobicy"
    source_label = "Jobicy"

    URL = "https://jobicy.com/api/v2/remote-jobs"

    def fetch(self, q: SearchQuery) -> list[NormalizedJob]:
        # Jobicy's `tag` param is too strict (exact-match). Skip it and filter
        # client-side instead — gives us the full 100-item firehose.
        params: dict[str, str | int] = {"count": min(max(q.limit, 50), 100)}
        data = self._get(self.URL, params=params)
        if not isinstance(data, dict):
            return []

        out: list[NormalizedJob] = []
        for j in data.get("jobs", []):
            title = j.get("jobTitle", "")
            description = j.get("jobDescription") or j.get("jobExcerpt") or ""
            tags_list = list(j.get("jobIndustry") or [])
            if q.q and not any_term_matches(f"{title} {description} {' '.join(tags_list)}", q.q):
                continue

            try:
                posted = datetime.fromisoformat(j["pubDate"].replace("Z", "+00:00"))
            except (KeyError, ValueError):
                posted = datetime.now(timezone.utc)
            if posted.tzinfo is None:
                posted = posted.replace(tzinfo=timezone.utc)

            jt = (j.get("jobType") or [""])[0] if isinstance(j.get("jobType"), list) else (j.get("jobType") or "")
            etype = _TYPE_MAP.get(jt.lower())

            lvl = (j.get("jobLevel") or "").lower()
            xp  = _LEVEL_MAP.get(lvl)

            location = j.get("jobGeo") or "Remote"
            out.append(NormalizedJob(
                id=NormalizedJob.make_id(self.source, j.get("id")),
                source=self.source,
                source_label=self.source_label,
                title=title,
                company=j.get("companyName", ""),
                company_logo=j.get("companyLogo") or None,
                location=location,
                is_remote=True,
                country=None,
                employment_type=etype,
                experience_level=xp,
                description_html=j.get("jobDescription") or j.get("jobExcerpt") or "",
                tags=list(j.get("jobIndustry") or []) + list(j.get("jobLevel") and [j["jobLevel"]] or []),
                salary_min=j.get("annualSalaryMin"),
                salary_max=j.get("annualSalaryMax"),
                salary_currency=j.get("salaryCurrency"),
                posted_at=posted,
                apply_url=j.get("url", ""),
            ))
        return out
