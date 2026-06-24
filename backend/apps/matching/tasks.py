from __future__ import annotations

import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="apps.matching.tasks.score_application")
def score_application_task(application_id: str) -> None:
    from apps.applications.models import Application
    from .services import score_pair

    app = Application.objects.select_related("student", "job").get(pk=application_id)
    ms = score_pair(student=app.student, job=app.job)
    app.score = ms.score
    app.score_breakdown = ms.breakdown
    app.save(update_fields=["score", "score_breakdown", "updated_at"])
    logger.info("scored.application", extra={"application_id": application_id, "score": float(ms.score)})


@shared_task(name="apps.matching.tasks.bulk_rematch_job")
def bulk_rematch_job_task(job_id: str) -> None:
    from apps.applications.models import Application
    from apps.jobs.models import Job
    from .services import score_pair

    job = Job.objects.get(pk=job_id)
    for app in Application.objects.filter(job=job).iterator():
        ms = score_pair(student=app.student, job=job)
        app.score = ms.score
        app.score_breakdown = ms.breakdown
        app.save(update_fields=["score", "score_breakdown"])
