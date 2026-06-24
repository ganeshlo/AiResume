from __future__ import annotations

import logging

from celery import shared_task
from django.db import transaction
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import Job, JobStatus

logger = logging.getLogger(__name__)


@shared_task(name="apps.jobs.tasks.embed_job")
def embed_job_task(job_id: str) -> None:
    from apps.ai_engine.pipelines.job_pipeline import embed_job
    embed_job(job_id)


def _enqueue_safe(task, *args) -> None:
    """Dispatch a Celery task without letting a broker outage break the request."""
    try:
        task.delay(*args)
    except Exception:  # noqa: BLE001
        logger.exception("celery_dispatch_failed", extra={"task": task.name, "args": args})


def _notify_students_safe(job_id: str) -> None:
    """Fan 'new job' notifications out to students — best-effort, never raises."""
    try:
        from apps.notifications.services import notify_students_of_new_job
        notify_students_of_new_job(job_id)
    except Exception:  # noqa: BLE001
        logger.exception("new_job_notification_failed", extra={"job_id": job_id})


def _notify_alerts_safe(job_id: str) -> None:
    """Match a newly-published job against student job alerts — best-effort."""
    try:
        from apps.alerts.services import notify_alerts_for_internal_job
        notify_alerts_for_internal_job(Job.objects.get(pk=job_id))
    except Exception:  # noqa: BLE001
        logger.exception("alert_match_failed", extra={"job_id": job_id})


@receiver(pre_save, sender=Job)
def _stash_previous_status(sender, instance: Job, **kwargs) -> None:
    """Remember the persisted status so ``post_save`` can spot transitions."""
    if instance._state.adding or instance.pk is None:
        instance._prev_status = None
        return
    instance._prev_status = (
        Job.objects.filter(pk=instance.pk).values_list("status", flat=True).first()
    )


@receiver(post_save, sender=Job)
def _on_job_saved(sender, instance: Job, created: bool, **kwargs) -> None:
    """Embed the JD and alert students the first time a job goes live."""
    if instance.status == JobStatus.DRAFT:
        return

    job_id = str(instance.id)
    prev_status = getattr(instance, "_prev_status", None)

    # Notify students the moment a job enters PUBLISHED (from draft/paused or a
    # direct publish). Registered before the embed dispatch so a broker error
    # there can never suppress it.
    if instance.status == JobStatus.PUBLISHED and prev_status != JobStatus.PUBLISHED:
        transaction.on_commit(lambda: _notify_students_safe(job_id))
        transaction.on_commit(lambda: _notify_alerts_safe(job_id))

    transaction.on_commit(lambda: _enqueue_safe(embed_job_task, job_id))

