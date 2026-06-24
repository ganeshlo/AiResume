"""Company-careers provider: fans out across Greenhouse / Lever / Ashby boards
for a curated list of ~70 well-known companies. All from the company's OWN ATS,
so the Apply button goes to their real careers page.

Each company board is cached for 1 hour to keep upstream traffic minimal.
"""
from __future__ import annotations

import html
import logging
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from urllib.parse import quote

import requests
from django.core.cache import cache

from ..schemas import NormalizedJob
from ._companies import all_company_boards
from ._match import any_term_matches
from .base import Provider, SearchQuery

log = logging.getLogger(__name__)

# ── tuning knobs ───────────────────────────────────────────────
_REQ_TIMEOUT     = 4.0     # short per-company; we run them in parallel
_BOARD_CACHE_TTL = 60 * 60 # 1 hour per company board
_MAX_WORKERS     = 24      # concurrent ATS requests
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (SmartHire) external-jobs-fetcher",
    "Accept":     "application/json",
}

# ── title → employment_type / experience_level heuristics ──────
_TITLE_TYPE_RE = re.compile(
    r"\b(intern(?:ship)?|part[- ]?time|contract(?:or)?|freelance|apprentice(?:ship)?|temporary)\b",
    re.I,
)
_TYPE_MAP = {
    "intern":         "INTERNSHIP",
    "internship":     "INTERNSHIP",
    "part-time":      "PART_TIME",
    "part time":      "PART_TIME",
    "parttime":       "PART_TIME",
    "contract":       "CONTRACT",
    "contractor":     "CONTRACT",
    "freelance":      "CONTRACT",
    "apprentice":     "APPRENTICESHIP",
    "apprenticeship": "APPRENTICESHIP",
    "temporary":      "TEMPORARY",
}
_LEVEL_PATTERNS = [
    ("EXECUTIVE", re.compile(r"\b(chief|vp|svp|head of|director|president)\b", re.I)),
    ("LEAD",      re.compile(r"\b(staff|principal|lead|architect)\b", re.I)),
    ("SENIOR",    re.compile(r"\b(senior|sr\.?|sr |sr$)", re.I)),
    ("ENTRY",     re.compile(r"\b(intern(?:ship)?|junior|jr\.?|graduate|entry[- ]level|new grad)\b", re.I)),
    ("MID",       re.compile(r"\b(mid[- ]level|ii|iii)\b", re.I)),
]


def _classify_title(title: str) -> tuple[str | None, str | None]:
    etype = None
    m = _TITLE_TYPE_RE.search(title or "")
    if m:
        etype = _TYPE_MAP.get(m.group(1).lower())
    xp = None
    for label, pat in _LEVEL_PATTERNS:
        if pat.search(title or ""):
            xp = label
            break
    return etype, xp


def _strip_html_to_text(s: str, limit: int = 280) -> str:
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html.unescape(re.sub(r"\s+", " ", s)).strip()
    return s[:limit]


# ────────────────────────────────────────────────────────────────
# ATS-specific fetchers — each returns list[NormalizedJob]
# ────────────────────────────────────────────────────────────────
def _fetch_greenhouse(slug: str) -> list[NormalizedJob]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{quote(slug)}/jobs?content=true"
    try:
        r = requests.get(url, headers=_HEADERS, timeout=_REQ_TIMEOUT)
        if r.status_code != 200:
            return []
        data = r.json()
    except (requests.RequestException, ValueError):
        return []

    company = data.get("meta", {}).get("name") or slug.title()
    out: list[NormalizedJob] = []
    for j in data.get("jobs", []):
        title    = j.get("title", "")
        location = (j.get("location") or {}).get("name", "") or "—"
        try:
            posted = datetime.fromisoformat(
                (j.get("updated_at") or j.get("created_at") or "").replace("Z", "+00:00")
            )
        except ValueError:
            posted = datetime.now(timezone.utc)
        if posted.tzinfo is None:
            posted = posted.replace(tzinfo=timezone.utc)

        etype, xp = _classify_title(title)
        out.append(NormalizedJob(
            id=NormalizedJob.make_id("careers", f"greenhouse:{slug}:{j.get('id')}"),
            source="careers",
            source_label=f"{company} careers",
            title=title,
            company=company,
            company_logo=None,
            location=location,
            is_remote="remote" in location.lower(),
            country=None,
            employment_type=etype,
            experience_level=xp,
            description_html=j.get("content", ""),
            tags=[d.get("name", "") for d in (j.get("departments") or [])],
            salary_min=None, salary_max=None, salary_currency=None,
            posted_at=posted,
            apply_url=j.get("absolute_url", ""),
        ))
    return out


_LEVER_COMMIT_MAP = {
    "fulltime":    "FULL_TIME",
    "full-time":   "FULL_TIME",
    "full time":   "FULL_TIME",
    "parttime":    "PART_TIME",
    "part-time":   "PART_TIME",
    "part time":   "PART_TIME",
    "internship":  "INTERNSHIP",
    "intern":      "INTERNSHIP",
    "contract":    "CONTRACT",
    "temporary":   "TEMPORARY",
}


def _fetch_lever(slug: str) -> list[NormalizedJob]:
    url = f"https://api.lever.co/v0/postings/{quote(slug)}?mode=json"
    try:
        r = requests.get(url, headers=_HEADERS, timeout=_REQ_TIMEOUT)
        if r.status_code != 200:
            return []
        data = r.json()
    except (requests.RequestException, ValueError):
        return []

    out: list[NormalizedJob] = []
    for j in (data if isinstance(data, list) else []):
        title    = j.get("text", "")
        cats     = j.get("categories") or {}
        location = cats.get("location", "") or "—"
        commit   = (cats.get("commitment") or "").lower()
        etype    = _LEVER_COMMIT_MAP.get(commit)
        _et2, xp = _classify_title(title)
        if not etype:
            etype = _et2

        try:
            ts = int(j.get("createdAt") or 0) / 1000.0
            posted = datetime.fromtimestamp(ts, tz=timezone.utc) if ts else datetime.now(timezone.utc)
        except (TypeError, ValueError):
            posted = datetime.now(timezone.utc)

        # Lever puts description in `descriptionPlain` or `description`
        desc = j.get("descriptionPlain") or j.get("description") or ""
        company = (j.get("hostedUrl") or "").split("/")[-3].title() if j.get("hostedUrl") else slug.title()

        out.append(NormalizedJob(
            id=NormalizedJob.make_id("careers", f"lever:{slug}:{j.get('id')}"),
            source="careers",
            source_label=f"{company} careers",
            title=title,
            company=company,
            company_logo=None,
            location=location,
            is_remote="remote" in location.lower(),
            country=None,
            employment_type=etype,
            experience_level=xp,
            description_html=desc,
            tags=[v for v in (cats.get("team"), cats.get("department")) if v],
            salary_min=None, salary_max=None, salary_currency=None,
            posted_at=posted,
            apply_url=j.get("hostedUrl", ""),
        ))
    return out


_ASHBY_TYPE_MAP = {
    "FullTime":   "FULL_TIME",
    "PartTime":   "PART_TIME",
    "Intern":     "INTERNSHIP",
    "Contract":   "CONTRACT",
    "Temporary":  "TEMPORARY",
}


def _fetch_ashby(slug: str) -> list[NormalizedJob]:
    url = f"https://api.ashbyhq.com/posting-api/job-board/{quote(slug)}?includeCompensation=true"
    try:
        r = requests.get(url, headers=_HEADERS, timeout=_REQ_TIMEOUT)
        if r.status_code != 200:
            return []
        data = r.json()
    except (requests.RequestException, ValueError):
        return []

    company = (data.get("apiVersion") and slug.title()) or slug.title()
    out: list[NormalizedJob] = []
    for j in data.get("jobs", []):
        title = j.get("title", "")
        loc = j.get("location") or ""
        etype = _ASHBY_TYPE_MAP.get(j.get("employmentType") or "")
        _et2, xp = _classify_title(title)
        if not etype:
            etype = _et2

        try:
            posted = datetime.fromisoformat((j.get("publishedAt") or "").replace("Z", "+00:00"))
        except ValueError:
            posted = datetime.now(timezone.utc)
        if posted.tzinfo is None:
            posted = posted.replace(tzinfo=timezone.utc)

        out.append(NormalizedJob(
            id=NormalizedJob.make_id("careers", f"ashby:{slug}:{j.get('id')}"),
            source="careers",
            source_label=f"{company} careers",
            title=title,
            company=company,
            company_logo=None,
            location=loc,
            is_remote=bool(j.get("isRemote")) or "remote" in loc.lower(),
            country=None,
            employment_type=etype,
            experience_level=xp,
            description_html=j.get("descriptionHtml") or j.get("descriptionPlain") or "",
            tags=[t for t in (j.get("department"), j.get("team")) if t],
            salary_min=None, salary_max=None, salary_currency=None,
            posted_at=posted,
            apply_url=j.get("jobUrl", ""),
        ))
    return out


_FETCHERS = {
    "greenhouse": _fetch_greenhouse,
    "lever":      _fetch_lever,
    "ashby":      _fetch_ashby,
}


def _cached_board(slug: str, ats: str) -> list[NormalizedJob]:
    """Wrap one company fetch in 1-hour cache."""
    key = f"xjobs_board:{ats}:{slug}"
    cached = cache.get(key)
    if cached is not None:
        # Cached as list[dict]; rebuild NormalizedJob objects on hit.
        try:
            return [_dict_to_job(d) for d in cached]
        except (TypeError, ValueError):
            pass

    fetcher = _FETCHERS.get(ats)
    if fetcher is None:
        return []
    jobs = fetcher(slug)
    try:
        cache.set(key, [j.to_dict() for j in jobs], _BOARD_CACHE_TTL)
    except Exception:                            # noqa: BLE001
        log.exception("failed to cache board %s/%s", ats, slug)
    return jobs


def _dict_to_job(d: dict) -> NormalizedJob:
    """Reconstruct NormalizedJob from its `to_dict()` shape (isoformat → datetime)."""
    posted_iso = d.pop("posted_at")
    posted = datetime.fromisoformat(posted_iso)
    return NormalizedJob(posted_at=posted, **d)


# ────────────────────────────────────────────────────────────────
# Provider — one instance fans out across ALL companies
# ────────────────────────────────────────────────────────────────
class CompanyCareersProvider(Provider):
    source       = "careers"
    source_label = "Company careers"
    category     = "company"
    timeout_sec  = 8.0

    def fetch(self, q: SearchQuery) -> list[NormalizedJob]:
        boards = all_company_boards()
        all_jobs: list[NormalizedJob] = []

        with ThreadPoolExecutor(max_workers=_MAX_WORKERS) as ex:
            futures = {ex.submit(_cached_board, slug, ats): (slug, ats) for slug, ats in boards}
            for fut in as_completed(futures):
                try:
                    all_jobs.extend(fut.result() or [])
                except Exception as exc:                  # noqa: BLE001
                    slug, ats = futures[fut]
                    log.warning("[careers/%s/%s] %s", ats, slug, exc)

        # Client-side filter (search across title + tags + brief desc)
        if q.q:
            kept: list[NormalizedJob] = []
            for j in all_jobs:
                blob = f"{j.title} {j.company} {' '.join(j.tags)} {_strip_html_to_text(j.description_html, 240)}"
                if any_term_matches(blob, q.q):
                    kept.append(j)
            all_jobs = kept
        if q.location:
            ql = q.location.lower()
            all_jobs = [j for j in all_jobs if ql in (j.location or "").lower()]
        if q.remote_only:
            all_jobs = [j for j in all_jobs if j.is_remote]

        return all_jobs
