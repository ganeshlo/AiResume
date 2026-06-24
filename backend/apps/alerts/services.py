"""Bookmark helpers + the alert-matching engine.

`notify_alerts_for_internal_job` / `notify_alerts_for_external_postings` are
called (best-effort, post-commit) from the jobs signal and the external-jobs
ingest pipeline respectively.
"""
from __future__ import annotations

import logging
import re

from django.utils import timezone

from .models import JobAlert, SavedJob

logger = logging.getLogger(__name__)

ALERT = "job.alert"


# ── bookmarks ─────────────────────────────────────────────────
def save_job(*, student, job_id=None, external_id=None) -> SavedJob:
    """Idempotently bookmark exactly one of an internal job / external posting."""
    if bool(job_id) == bool(external_id):
        raise ValueError("Provide exactly one of job_id or external_job_id.")

    if job_id:
        from apps.jobs.models import Job
        if not Job.objects.filter(pk=job_id).exists():
            raise ValueError("Job not found.")
        obj, _ = SavedJob.objects.get_or_create(student=student, job_id=job_id)
    else:
        from apps.external_jobs.models import ExternalJobPosting
        if not ExternalJobPosting.objects.filter(pk=external_id).exists():
            raise ValueError("External job not found.")
        obj, _ = SavedJob.objects.get_or_create(student=student, external_id=external_id)
    return obj


# ── alert matching ────────────────────────────────────────────
def _terms(s: str) -> list[str]:
    return [t for t in re.split(r"[,\s]+", (s or "").strip().lower()) if t]


def _matches(alert: JobAlert, *, text, location, employment_type, experience_level, is_remote) -> bool:
    kws = _terms(alert.keywords)
    if kws and not any(k in text for k in kws):
        return False
    if alert.location and alert.location.lower() not in (location or "").lower():
        return False
    if alert.employment_type and employment_type and alert.employment_type != employment_type:
        return False
    if alert.experience_level and experience_level and alert.experience_level != experience_level:
        return False
    if alert.remote_only and not is_remote:
        return False
    return True


def _notify_safe(**kwargs) -> None:
    try:
        from apps.notifications.services import notify
        notify(**kwargs)
    except Exception:  # noqa: BLE001
        logger.exception("alert_notify_failed", extra=kwargs)


def notify_alerts_for_internal_job(job) -> int:
    """Notify students whose active alert matches a newly-published internal job."""
    text = " ".join(filter(None, [
        job.title, job.description, job.requirements, job.responsibilities,
    ])).lower()
    employment_type = getattr(job, "job_type", "") or ""
    is_remote = getattr(job, "work_mode", "") == "REMOTE"
    location = job.location or ""

    alerts = list(
        JobAlert.objects.filter(is_active=True, sources__in=["all", "internal"])
        .select_related("student__user")
    )
    matched = [
        a for a in alerts
        if _matches(a, text=text, location=location, employment_type=employment_type,
                    experience_level="", is_remote=is_remote)
    ]

    seen: set = set()
    for a in matched:
        uid = a.student.user_id
        if uid in seen:
            continue
        _notify_safe(
            user=a.student.user, type=ALERT,
            title=f"Job alert: {job.title}",
            body=f"A new job matches your alert{(' “' + a.name + '”') if a.name else ''}.",
            payload={"job_id": str(job.id), "kind": "internal", "link": f"/student/jobs/{job.id}"},
        )
        seen.add(uid)

    if matched:
        JobAlert.objects.filter(pk__in=[a.pk for a in matched]).update(last_matched_at=timezone.now())
    return len(seen)


def notify_alerts_for_external_postings(postings) -> int:
    """Notify students whose active alert matches any newly-ingested external posting."""
    alerts = list(
        JobAlert.objects.filter(is_active=True, sources__in=["all", "external"])
        .select_related("student__user")
    )
    if not alerts:
        return 0

    matched_pks: set = set()
    notified = 0
    for p in postings:
        text = f"{p.title} {p.description_html} {' '.join(p.tags or [])}".lower()
        location = p.location or ""
        employment_type = p.employment_type or ""
        experience_level = p.experience_level or ""
        is_remote = bool(p.is_remote)

        seen: set = set()
        for a in alerts:
            if not _matches(a, text=text, location=location, employment_type=employment_type,
                            experience_level=experience_level, is_remote=is_remote):
                continue
            matched_pks.add(a.pk)
            if a.student.user_id in seen:
                continue
            _notify_safe(
                user=a.student.user, type=ALERT,
                title=f"Job alert: {p.title}",
                body=f"{p.company} — matches your alert{(' “' + a.name + '”') if a.name else ''}.",
                payload={"external_job_id": str(p.id), "kind": "external",
                         "link": f"/student/external-jobs/{p.id}"},
            )
            seen.add(a.student.user_id)
            notified += 1

    if matched_pks:
        JobAlert.objects.filter(pk__in=matched_pks).update(last_matched_at=timezone.now())
    return notified
