"""JSearch (RapidAPI) — aggregates LinkedIn, Indeed, ZipRecruiter, Glassdoor.
Docs: https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch

Free tier: 200 requests/month — perfect for a demo.
Provide the API key as env var RAPIDAPI_JSEARCH_KEY (or set
EXTERNAL_JOBS_RAPIDAPI_KEY).  Provider self-disables when no key.
"""
from __future__ import annotations

from datetime import datetime, timezone

from django.conf import settings

from ..schemas import NormalizedJob
from .base import Provider, SearchQuery

_TYPE_MAP = {
    "FULLTIME":      "FULL_TIME",
    "PARTTIME":      "PART_TIME",
    "CONTRACTOR":    "CONTRACT",
    "INTERN":        "INTERNSHIP",
    "INTERNSHIP":    "INTERNSHIP",
}

# JSearch encodes experience as `job_required_experience.required_experience_in_months`.
def _xp_from_months(months: int | None) -> str | None:
    if not months:           return None
    if months < 24:          return "ENTRY"
    if months < 60:          return "MID"
    if months < 120:         return "SENIOR"
    return "LEAD"


class JSearchProvider(Provider):
    source       = "jsearch"
    source_label = "JSearch (LinkedIn / Indeed)"

    URL = "https://jsearch.p.rapidapi.com/search"

    @property
    def enabled(self) -> bool:
        return bool(getattr(settings, "EXTERNAL_JOBS_RAPIDAPI_KEY", ""))

    def fetch(self, q: SearchQuery) -> list[NormalizedJob]:
        if not q.q and not q.location:
            return []
        query = q.q or "software"
        if q.location:
            query = f"{query} in {q.location}"
        if q.remote_only:
            query = f"{query} remote"

        # JSearch date_posted accepts: all | today | 3days | week | month
        date_posted = "week" if q.max_days_old <= 7 else "month"

        params: dict[str, str | int] = {
            "query":       query,
            "page":        1,
            "num_pages":   1,
            "date_posted": date_posted,
        }
        if q.employment_type == "FULL_TIME":   params["employment_types"] = "FULLTIME"
        elif q.employment_type == "PART_TIME": params["employment_types"] = "PARTTIME"
        elif q.employment_type == "CONTRACT":  params["employment_types"] = "CONTRACTOR"
        elif q.employment_type == "INTERNSHIP":params["employment_types"] = "INTERN"
        if q.country:
            params["country"] = q.country.lower()

        headers = {
            "X-RapidAPI-Key":  settings.EXTERNAL_JOBS_RAPIDAPI_KEY,
            "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
        }
        data = self._get(self.URL, params=params, headers=headers)
        if not isinstance(data, dict):
            return []

        out: list[NormalizedJob] = []
        for j in data.get("data", []):
            try:
                ts = j.get("job_posted_at_timestamp")
                posted = (datetime.fromtimestamp(int(ts), tz=timezone.utc)
                          if ts else datetime.now(timezone.utc))
            except (TypeError, ValueError):
                posted = datetime.now(timezone.utc)

            etype = _TYPE_MAP.get((j.get("job_employment_type") or "").upper())
            xp = _xp_from_months((j.get("job_required_experience") or {})
                                  .get("required_experience_in_months"))

            location = ", ".join(filter(None, [j.get("job_city"), j.get("job_state"), j.get("job_country")])) \
                       or "Remote"

            out.append(NormalizedJob(
                id=NormalizedJob.make_id(self.source, j.get("job_id")),
                source=self.source,
                source_label=self.source_label,
                title=j.get("job_title", ""),
                company=j.get("employer_name", ""),
                company_logo=j.get("employer_logo") or None,
                location=location,
                is_remote=bool(j.get("job_is_remote")),
                country=j.get("job_country"),
                employment_type=etype,
                experience_level=xp,
                description_html=j.get("job_description", ""),
                tags=list(j.get("job_required_skills") or [])[:8],
                salary_min=j.get("job_min_salary"),
                salary_max=j.get("job_max_salary"),
                salary_currency=j.get("job_salary_currency"),
                posted_at=posted,
                apply_url=j.get("job_apply_link") or j.get("job_google_link") or "",
            ))
            if len(out) >= q.limit:
                break
        return out
