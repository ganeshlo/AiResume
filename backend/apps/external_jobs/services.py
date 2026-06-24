"""Aggregator service: fans out across providers (concurrent), dedupes,
filters by freshness window + filters, ranks (title-match + recency).

Cached in Redis for 10 minutes per query.
"""
from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone

from django.core.cache import cache
from django.utils import timezone as djtz

from .providers import SearchQuery, all_providers
from .providers._match import all_terms_match, any_term_matches, tokens
from .schemas import NormalizedJob

log = logging.getLogger(__name__)

CACHE_TTL_SEC = 10 * 60   # 10 minutes
MAX_RESULTS   = 1500      # hard upper bound


def _cache_key(q: SearchQuery, *, official_only: bool) -> str:
    return ("xjobs:"
            f"q={q.q.lower()}|loc={q.location.lower()}|c={q.country.lower()}"
            f"|et={q.employment_type}|xp={q.experience_level}|r={int(q.remote_only)}"
            f"|d={q.max_days_old}|n={q.limit}|off={int(official_only)}")


def _rank(j: NormalizedJob, q_tokens: set[str]) -> tuple[int, float]:
    """Sort key: title-token overlap first, then recency."""
    if not q_tokens:
        return (0, j.posted_at.timestamp())
    overlap = len(q_tokens & tokens(j.title))
    return (overlap, j.posted_at.timestamp())


def aggregate(q: SearchQuery, *, official_only: bool = False) -> dict:
    """Run the search across all enabled providers in parallel."""
    key = _cache_key(q, official_only=official_only)
    cached = cache.get(key)
    if cached is not None:
        return cached

    providers = all_providers(official_only=official_only)
    raw: list[NormalizedJob] = []
    source_stats: dict[str, dict[str, int | str]] = {}

    with ThreadPoolExecutor(max_workers=max(len(providers), 1)) as ex:
        futures = {ex.submit(p.fetch, q): p for p in providers}
        for fut in as_completed(futures):
            p = futures[fut]
            try:
                items = fut.result() or []
                raw.extend(items)
                source_stats[p.source] = {
                    "label": p.source_label, "count": len(items),
                    "category": p.category, "ok": True,
                }
            except Exception as exc:                          # noqa: BLE001
                log.exception("[%s] provider error", p.source)
                source_stats[p.source] = {
                    "label": p.source_label, "count": 0,
                    "category": p.category, "ok": False, "error": str(exc),
                }

    # ── 1. Freshness window ─────────────────────────────────────────
    cutoff = datetime.now(timezone.utc) - timedelta(days=q.max_days_old)
    fresh = [j for j in raw if j.posted_at >= cutoff]

    # ── 2. Hard filters (employment_type / xp / remote / country) ──
    def _meta_ok(j: NormalizedJob) -> bool:
        if q.employment_type  and j.employment_type  and j.employment_type  != q.employment_type:
            return False
        if q.experience_level and j.experience_level and j.experience_level != q.experience_level:
            return False
        if q.remote_only and not j.is_remote:
            return False
        if q.country and j.country and j.country.upper() != q.country.upper():
            return False
        return True
    filtered = [j for j in fresh if _meta_ok(j)]

    # ── 3. AND-search across title+company+tags, with OR fallback ──
    if q.q:
        def _hay(j: NormalizedJob) -> str:
            return f"{j.title} {j.company} {' '.join(j.tags)}"
        strict = [j for j in filtered if all_terms_match(_hay(j), q.q)]
        matched = strict if len(strict) >= 5 else [
            j for j in filtered if any_term_matches(_hay(j), q.q)
        ]
    else:
        matched = filtered

    # ── 4. Dedup by (title, company, location) — keep newest ───────
    seen: dict[str, NormalizedJob] = {}
    for j in sorted(matched, key=lambda x: x.posted_at, reverse=True):
        k = NormalizedJob.dedup_key(j.title, j.company, j.location)
        if k not in seen:
            seen[k] = j

    # ── 5. Re-rank: title-token overlap then recency ───────────────
    q_tok = tokens(q.q) if q.q else set()
    deduped = sorted(seen.values(), key=lambda x: _rank(x, q_tok), reverse=True)

    cap = min(max(q.limit, 50), MAX_RESULTS)
    payload = {
        "count":      len(deduped),
        "sources":    source_stats,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "results":    [j.to_dict() for j in deduped[:cap]],
    }
    cache.set(key, payload, CACHE_TTL_SEC)
    return payload


# ──────────────────────────────────────────────────────────────
# Persistence + notifications for newly-seen external postings
# ──────────────────────────────────────────────────────────────
def _as_dict(job) -> dict:
    return job.to_dict() if hasattr(job, "to_dict") else dict(job)


def _parse_dt(value):
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str):
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return djtz.now()
    else:
        return djtz.now()
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def upsert_postings(jobs) -> list:
    """Persist a snapshot of each NormalizedJob (or its ``to_dict``).

    Returns only the postings that were *newly* created, so callers can notify
    students about genuinely fresh listings (idempotent across runs).
    """
    from .models import ExternalJobPosting

    by_id: dict[str, dict] = {}
    for job in jobs:
        d = _as_dict(job)
        ext_id = d.get("id")
        if ext_id and ext_id not in by_id:
            by_id[ext_id] = d
    if not by_id:
        return []

    existing = set(
        ExternalJobPosting.objects
        .filter(external_id__in=list(by_id))
        .values_list("external_id", flat=True)
    )

    to_create = [
        ExternalJobPosting(
            external_id=ext_id,
            source=(d.get("source") or "")[:50],
            source_label=(d.get("source_label") or "")[:100],
            title=(d.get("title") or "")[:255],
            company=(d.get("company") or "")[:255],
            company_logo=(d.get("company_logo") or "")[:1000],
            location=(d.get("location") or "")[:255],
            is_remote=bool(d.get("is_remote")),
            country=(d.get("country") or "")[:10],
            employment_type=(d.get("employment_type") or "")[:20],
            experience_level=(d.get("experience_level") or "")[:20],
            description_html=d.get("description_html") or "",
            tags=d.get("tags") or [],
            salary_min=d.get("salary_min"),
            salary_max=d.get("salary_max"),
            salary_currency=(d.get("salary_currency") or "")[:10],
            apply_url=(d.get("apply_url") or "")[:1000],
            posted_at=_parse_dt(d.get("posted_at")),
        )
        for ext_id, d in by_id.items()
        if ext_id not in existing
    ]
    if not to_create:
        return []

    ExternalJobPosting.objects.bulk_create(to_create, ignore_conflicts=True, batch_size=500)
    return to_create


def ingest_and_notify(jobs, *, max_notify: int = 10) -> dict:
    """Persist new external postings and notify students about the freshest ones."""
    new_postings = upsert_postings(jobs)
    notified = 0
    if new_postings:
        to_notify = sorted(new_postings, key=lambda p: p.posted_at, reverse=True)
        if max_notify and max_notify > 0:
            to_notify = to_notify[:max_notify]
        try:
            from apps.notifications.services import notify_students_of_external_jobs
            notify_students_of_external_jobs(to_notify)
            notified = len(to_notify)
        except Exception:  # noqa: BLE001 — never let notification errors break ingestion
            log.exception("external_job_notify_failed")

        # Targeted job-alert matches across *all* new postings (best-effort).
        try:
            from apps.alerts.services import notify_alerts_for_external_postings
            notify_alerts_for_external_postings(new_postings)
        except Exception:  # noqa: BLE001
            log.exception("external_alert_match_failed")
    return {"persisted": len(new_postings), "notified": notified}
