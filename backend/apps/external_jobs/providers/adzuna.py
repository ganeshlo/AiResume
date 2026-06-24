"""Adzuna — broad global aggregator (incl. India). Requires app_id+app_key.
Docs: https://developer.adzuna.com/docs/search
Free tier: ~1000 requests/month per app.
"""
from __future__ import annotations

from datetime import datetime, timezone

from django.conf import settings

from ..schemas import NormalizedJob
from .base import Provider, SearchQuery

# Map Adzuna contract_time / contract_type → our EMPLOYMENT_TYPES.
_CONTRACT_TIME = {"full_time": "FULL_TIME", "part_time": "PART_TIME"}
_CONTRACT_TYPE = {"permanent": "FULL_TIME", "contract": "CONTRACT"}


class AdzunaProvider(Provider):
    source       = "adzuna"
    source_label = "Adzuna"

    URL_TEMPLATE = "https://api.adzuna.com/v1/api/jobs/{country}/search/1"

    @property
    def enabled(self) -> bool:
        return bool(getattr(settings, "EXTERNAL_JOBS_ADZUNA_APP_ID", "")) and \
               bool(getattr(settings, "EXTERNAL_JOBS_ADZUNA_APP_KEY", ""))

    def fetch(self, q: SearchQuery) -> list[NormalizedJob]:
        country = (q.country or "in").lower()   # default to India
        url = self.URL_TEMPLATE.format(country=country)
        params: dict[str, str | int] = {
            "app_id":  settings.EXTERNAL_JOBS_ADZUNA_APP_ID,
            "app_key": settings.EXTERNAL_JOBS_ADZUNA_APP_KEY,
            "results_per_page": min(q.limit, 50),
            "max_days_old":     max(1, min(q.max_days_old, 30)),
            "content-type":     "application/json",
        }
        if q.q:                    params["what"] = q.q
        if q.location:             params["where"] = q.location
        if q.employment_type == "FULL_TIME":  params["full_time"] = 1
        if q.employment_type == "PART_TIME":  params["part_time"] = 1
        if q.employment_type == "CONTRACT":   params["contract"]  = 1

        data = self._get(url, params=params)
        if not isinstance(data, dict):
            return []

        out: list[NormalizedJob] = []
        for j in data.get("results", []):
            try:
                posted = datetime.fromisoformat(j["created"].replace("Z", "+00:00"))
            except (KeyError, ValueError):
                posted = datetime.now(timezone.utc)
            if posted.tzinfo is None:
                posted = posted.replace(tzinfo=timezone.utc)

            etype = (_CONTRACT_TIME.get(j.get("contract_time") or "")
                     or _CONTRACT_TYPE.get(j.get("contract_type") or ""))

            company = (j.get("company") or {}).get("display_name", "")
            location = (j.get("location") or {}).get("display_name", "") or "—"

            out.append(NormalizedJob(
                id=NormalizedJob.make_id(self.source, j.get("id")),
                source=self.source,
                source_label=self.source_label,
                title=j.get("title", ""),
                company=company,
                company_logo=None,
                location=location,
                is_remote="remote" in location.lower(),
                country=country.upper(),
                employment_type=etype,
                experience_level=None,
                description_html=j.get("description", ""),
                tags=[c.get("label", "") for c in (j.get("category") or {}).get("tag", [])] if isinstance(j.get("category"), dict) else [],
                salary_min=j.get("salary_min"),
                salary_max=j.get("salary_max"),
                salary_currency=country.upper(),
                posted_at=posted,
                apply_url=j.get("redirect_url", ""),
            ))
        return out
