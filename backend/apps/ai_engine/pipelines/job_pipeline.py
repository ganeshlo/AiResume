"""Job embedding pipeline."""
from __future__ import annotations

import logging

from apps.jobs.models import Job, JobEmbedding

from ..clients.embedding_client import embed_one

logger = logging.getLogger(__name__)


def embed_job(job_id: str) -> None:
    job = Job.objects.prefetch_related("skill_requirements__skill").get(pk=job_id)
    text = _compose_jd_text(job)
    vec = embed_one(text)
    JobEmbedding.objects.update_or_create(
        job=job,
        defaults={"model_name": "all-MiniLM-L6-v2", "embedding": vec},
    )
    logger.info("job.embedded", extra={"job_id": job_id})


def _compose_jd_text(job: Job) -> str:
    skills_csv = ", ".join(sr.skill.name for sr in job.skill_requirements.all())
    return "\n".join(filter(None, [
        f"Title: {job.title}",
        f"Company: {job.company.name}",
        f"Description:\n{job.description}",
        f"Responsibilities:\n{job.responsibilities}",
        f"Requirements:\n{job.requirements}",
        f"Required skills: {skills_csv}",
    ]))
