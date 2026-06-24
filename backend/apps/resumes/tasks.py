"""Celery tasks for the resumes module — delegates to ai_engine pipelines."""
from __future__ import annotations

import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(
    name="apps.resumes.tasks.parse_resume",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
    acks_late=True,
)
def parse_resume_task(resume_id: str) -> None:
    """Parse + extract + embed a freshly uploaded resume."""
    from apps.ai_engine.pipelines.resume_pipeline import process_resume

    logger.info("parse_resume_task.start", extra={"resume_id": resume_id})
    process_resume(resume_id)
    logger.info("parse_resume_task.done",  extra={"resume_id": resume_id})


@shared_task(name="apps.resumes.tasks.embed_resume")
def embed_resume_task(resume_id: str) -> None:
    from apps.ai_engine.pipelines.resume_pipeline import embed_resume
    embed_resume(resume_id)
