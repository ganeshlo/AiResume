from __future__ import annotations

import logging

from celery import shared_task
from django.contrib.auth import get_user_model
from django.core.mail import send_mail

from .models import Notification, NotificationPreference

logger = logging.getLogger(__name__)

# Notification type identifiers (keep in sync with the frontend TYPE_ICON map).
NEW_JOB = "job.posted"
EXTERNAL_JOB = "external_job.posted"
JOB_ALERT = "job.alert"
INTERVIEW = "interview.scheduled"


# ── preference categories ─────────────────────────────────────
# Catalog surfaced to the settings UI; muting a key suppresses *both* channels.
CATEGORIES: list[dict] = [
    {"key": "application",        "label": "Application updates",
     "description": "Status changes on jobs you applied to · new applicants on your jobs."},
    {"key": "interview",          "label": "Interview invitations",
     "description": "When a recruiter schedules an interview with you."},
    {"key": "job.posted",         "label": "New internal jobs",
     "description": "A company posts a new role on SmartHire."},
    {"key": "external_job.posted","label": "New external jobs",
     "description": "Fresh roles aggregated from external job boards."},
    {"key": "job.alert",          "label": "Job alert matches",
     "description": "A new job matches one of your saved alerts."},
    {"key": "company",            "label": "Company & account",
     "description": "Company verification and account notices."},
]
CATEGORY_KEYS = {c["key"] for c in CATEGORIES}


def category_of(notification_type: str) -> str:
    """Map a notification type string to a preference category key."""
    t = notification_type or ""
    if t.startswith("application."):
        return "application"
    if t.startswith("interview."):
        return "interview"
    if t.startswith("company."):
        return "company"
    if t == NEW_JOB:
        return "job.posted"
    if t == EXTERNAL_JOB:
        return "external_job.posted"
    if t == JOB_ALERT:
        return "job.alert"
    return "other"  # uncatalogued types are never muted


def _muted(pref, category: str) -> bool:
    return bool(pref) and category in (pref.muted_categories or [])


def _wants_in_app(pref, category: str) -> bool:
    if pref is None:
        return True  # sensible default for users without a saved preference row
    return pref.in_app_enabled and not _muted(pref, category)


def _wants_email(pref, category: str) -> bool:
    if pref is None:
        return True
    return pref.email_enabled and not _muted(pref, category)


def notify(*, user, type: str, title: str, body: str = "", payload: dict | None = None) -> Notification | None:
    """Persist an in-app notification + dispatch email, respecting user prefs.

    Returns the created ``Notification`` or ``None`` when the user has muted
    this category / disabled in-app delivery.
    """
    prefs, _ = NotificationPreference.objects.get_or_create(user=user)
    category = category_of(type)
    if not _wants_in_app(prefs, category):
        return None

    n = Notification.objects.create(user=user, type=type, title=title, body=body, payload=payload or {})
    if _wants_email(prefs, category) and user.email:
        send_notification_email_task.delay(str(n.id))
    return n


def notify_many(
    *,
    users,
    type: str,
    title: str,
    body: str = "",
    payload: dict | None = None,
) -> list[Notification]:
    """Fan a single notification out to many users efficiently.

    In-app rows are written in one ``bulk_create`` so this stays fast even for
    thousands of recipients. Per-user preferences gate both channels: users who
    muted this category (or disabled in-app) are skipped; emails are queued
    best-effort and a broker hiccup can never lose the in-app rows.
    """
    users = list(users)
    if not users:
        return []

    payload = payload or {}
    category = category_of(type)
    prefs = {
        p.user_id: p
        for p in NotificationPreference.objects.filter(user__in=users)
    }

    recipients = [u for u in users if _wants_in_app(prefs.get(u.id), category)]
    if not recipients:
        return []

    rows = [
        Notification(user=u, type=type, title=title, body=body, payload=payload)
        for u in recipients
    ]
    created = Notification.objects.bulk_create(rows, batch_size=500)

    # Email fan-out — gated by per-user preference, never fatal.
    try:
        for n in created:
            if _wants_email(prefs.get(n.user_id), category) and n.user.email:
                send_notification_email_task.delay(str(n.id))
    except Exception:  # noqa: BLE001 — emails are a bonus, not a requirement
        logger.exception("bulk_email_dispatch_failed", extra={"type": type})

    return created


def notify_students_of_new_job(job_or_id) -> list[Notification]:
    """Tell every active student that a new job has just been published."""
    from apps.jobs.models import Job

    job = (
        job_or_id
        if isinstance(job_or_id, Job)
        else Job.objects.select_related("company").get(pk=job_or_id)
    )

    User = get_user_model()
    students = User.objects.filter(student_profile__isnull=False, is_active=True)

    where = f" · {job.location}" if job.location else ""
    return notify_many(
        users=students,
        type=NEW_JOB,
        title=f"New job: {job.title}",
        body=f"{job.company.name} is hiring for {job.title}{where}.",
        payload={
            "job_id": str(job.id),
            "company": job.company.name,
            "link": f"/student/jobs/{job.id}",
        },
    )


@shared_task(name="apps.notifications.tasks.notify_new_job")
def notify_students_of_new_job_task(job_id: str) -> None:
    """Celery entry-point so production can offload the fan-out."""
    notify_students_of_new_job(job_id)


def notify_students_of_external_jobs(postings) -> list[Notification]:
    """Notify every active student about each newly-seen external posting.

    Each notification deep-links to the in-app external-job detail page where
    the student can read the listing and apply on the source site.
    """
    postings = list(postings)
    if not postings:
        return []

    User = get_user_model()
    students = list(User.objects.filter(student_profile__isnull=False, is_active=True))
    if not students:
        return []

    created: list[Notification] = []
    for p in postings:
        where = f" · {p.location}" if p.location else ""
        created += notify_many(
            users=students,
            type=EXTERNAL_JOB,
            title=f"New job: {p.title}",
            body=f"{p.company}{where} — via {p.source_label}",
            payload={
                "external_job_id": str(p.id),
                "company": p.company,
                "source": p.source_label,
                "apply_url": p.apply_url,
                "link": f"/student/external-jobs/{p.id}",
            },
        )
    return created


@shared_task(name="apps.notifications.tasks.send_email")
def send_notification_email_task(notification_id: str) -> None:
    n = Notification.objects.select_related("user").get(pk=notification_id)
    send_mail(
        subject=n.title,
        message=n.body,
        from_email=None,
        recipient_list=[n.user.email],
        fail_silently=False,
    )
