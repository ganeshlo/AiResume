"""Application business logic + FSM enforcement."""
from __future__ import annotations

import logging

from django.conf import settings
from django.db import transaction

from apps.jobs.models import Job
from apps.resumes.models import Resume
from apps.students.models import StudentProfile

from .constants import ALLOWED_TRANSITIONS, ApplicationStatus
from .models import Application, ApplicationStatusHistory, InterviewSchedule

logger = logging.getLogger(__name__)


def _notify_safe(**kwargs) -> None:
    """Best-effort wrapper around notifications.services.notify — never raise."""
    try:
        from apps.notifications.services import notify
        notify(**kwargs)
    except Exception:  # noqa: BLE001
        logger.exception("notification_failed", extra=kwargs)


class InvalidStatusTransition(ValueError):
    pass


class NoResumeOnFile(ValueError):
    """Raised when the student has no resume to apply with."""


@transaction.atomic
def create_application(*, student: StudentProfile, job: Job, resume: Resume | None = None,
                       cover_letter: str = "") -> Application:
    """Create a new application.

    If `resume` is None, picks the student's primary resume, then falls back
    to the most-recent one. Raises `NoResumeOnFile` if the student has none.
    """
    if Application.objects.filter(student=student, job=job).exists():
        raise ValueError("You have already applied to this job.")

    if resume is None:
        resume = (
            Resume.objects.filter(student=student, is_primary=True).first()
            or Resume.objects.filter(student=student).order_by("-created_at").first()
        )
    if resume is None:
        raise NoResumeOnFile("Please upload a resume before applying to jobs.")

    application = Application.objects.create(
        student=student, job=job, resume=resume, cover_letter=cover_letter,
        status=ApplicationStatus.APPLIED,
    )
    ApplicationStatusHistory.objects.create(
        application=application,
        from_status=None, to_status=ApplicationStatus.APPLIED,
        note="Application created.",
    )

    _schedule_score(application)

    # Notify recruiter(s) of the new application (best-effort, post-commit).
    def _notify_new_app():
        company = getattr(job, "company", None)
        if not company:
            return
        from apps.recruiters.models import RecruiterProfile
        recruiters = RecruiterProfile.objects.filter(company=company).select_related("user")
        for r in recruiters:
            _notify_safe(
                user=r.user,
                type="application.created",
                title=f"New application for {job.title}",
                body=f"{student.first_name} {student.last_name} applied to {job.title}.",
                payload={"application_id": str(application.id), "job_id": str(job.id)},
            )
    transaction.on_commit(_notify_new_app)

    return application


def _schedule_score(application: Application) -> None:
    """Run the matching scorer either inline (dev) or via Celery (prod)."""
    if settings.AI_ENGINE.get("EAGER_SCORING", True):
        # Synchronous fallback — useful when Celery isn't running.
        from apps.matching.services import score_pair
        try:
            ms = score_pair(student=application.student, job=application.job)
            application.score = ms.score
            application.score_breakdown = ms.breakdown
            application.save(update_fields=["score", "score_breakdown", "updated_at"])
        except Exception:  # noqa: BLE001
            logger.exception("eager_scoring_failed", extra={"application_id": str(application.id)})
        return

    from apps.matching.tasks import score_application_task
    transaction.on_commit(lambda: score_application_task.delay(str(application.id)))


@transaction.atomic
def change_status(*, application: Application, to_status: str, actor, note: str = "") -> Application:
    if to_status not in ALLOWED_TRANSITIONS.get(application.status, set()):
        raise InvalidStatusTransition(
            f"Cannot transition from {application.status} → {to_status}"
        )
    from_status = application.status
    application.status = to_status
    application.save(update_fields=["status", "updated_at"])
    ApplicationStatusHistory.objects.create(
        application=application,
        from_status=from_status, to_status=to_status,
        changed_by=actor, note=note,
    )

    # Notify the student of any non-self-driven status change.
    def _notify_status_change():
        student_user = getattr(application.student, "user", None)
        if not student_user or to_status == ApplicationStatus.WITHDRAWN:
            return
        job_title = getattr(application.job, "title", "your application")
        _notify_safe(
            user=student_user,
            type=f"application.status.{to_status.lower()}",
            title=f"Your application is now {to_status.title()}",
            body=f"Status of your application for {job_title} changed: {from_status} → {to_status}.",
            payload={
                "application_id": str(application.id),
                "from_status":    from_status,
                "to_status":      to_status,
            },
        )
    transaction.on_commit(_notify_status_change)

    return application


def withdraw(application: Application, actor) -> Application:
    return change_status(application=application, to_status=ApplicationStatus.WITHDRAWN,
                         actor=actor, note="Withdrawn by student.")


@transaction.atomic
def schedule_interview(
    *, application: Application, actor,
    scheduled_at, duration_minutes: int = 60, mode: str = "",
    meeting_link: str = "", round_name: str = "", notes: str = "",
) -> "InterviewSchedule":
    """Create an interview for an application and notify the candidate.

    If the application's status allows it, it is advanced to INTERVIEW inline
    (single history row, no duplicate status notification) so the recruiter
    pipeline reflects reality. The candidate gets one rich `interview.scheduled`
    notification, gated by their preferences.
    """
    interview = InterviewSchedule.objects.create(
        application=application,
        scheduled_at=scheduled_at,
        duration_minutes=duration_minutes or 60,
        mode=mode or "",
        meeting_link=meeting_link or "",
        round_name=round_name or "",
        notes=notes or "",
    )

    # Advance the funnel to INTERVIEW when the FSM permits (inline, no notify).
    if ApplicationStatus.INTERVIEW in ALLOWED_TRANSITIONS.get(application.status, set()):
        prev = application.status
        application.status = ApplicationStatus.INTERVIEW
        application.save(update_fields=["status", "updated_at"])
        ApplicationStatusHistory.objects.create(
            application=application, from_status=prev, to_status=ApplicationStatus.INTERVIEW,
            changed_by=actor, note="Interview scheduled.",
        )

    def _notify_candidate():
        student_user = getattr(application.student, "user", None)
        if not student_user:
            return
        job_title = getattr(application.job, "title", "your application")
        when = interview.scheduled_at.strftime("%b %d, %Y · %H:%M")
        where = f" ({interview.mode})" if interview.mode else ""
        _notify_safe(
            user=student_user,
            type="interview.scheduled",
            title=f"Interview scheduled — {job_title}",
            body=f"{job_title}: interview on {when}{where}.",
            payload={
                "application_id": str(application.id),
                "interview_id":   str(interview.id),
                "link":           "/student/interviews",
            },
        )
    transaction.on_commit(_notify_candidate)

    return interview
