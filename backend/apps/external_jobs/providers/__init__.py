"""Provider registry — each implementation fetches from one upstream API."""
from .base import Provider, SearchQuery
from .adzuna import AdzunaProvider
from .arbeitnow import ArbeitnowProvider
from .careers import CompanyCareersProvider
from .jobicy import JobicyProvider
from .jsearch import JSearchProvider
from .remotive import RemotiveProvider
from .themuse import TheMuseProvider
from .wwr import WeWorkRemotelyProvider


def all_providers(*, official_only: bool = False) -> list[Provider]:
    """Return every provider currently enabled.

    `official_only=True` keeps only providers that hit company-owned ATS
    boards (Greenhouse / Lever / Ashby) — used when the SPA flips the
    "Company careers only" filter.
    """
    candidates: list[Provider] = [
        CompanyCareersProvider(),
        RemotiveProvider(),
        ArbeitnowProvider(),
        JobicyProvider(),
        WeWorkRemotelyProvider(),
        TheMuseProvider(),
        AdzunaProvider(),
        JSearchProvider(),
    ]
    enabled = [p for p in candidates if p.enabled]
    if official_only:
        enabled = [p for p in enabled if p.category == "company"]
    return enabled


__all__ = [
    "Provider", "SearchQuery", "all_providers",
    "CompanyCareersProvider",
    "RemotiveProvider", "ArbeitnowProvider", "JobicyProvider",
    "WeWorkRemotelyProvider", "TheMuseProvider",
    "AdzunaProvider", "JSearchProvider",
]
