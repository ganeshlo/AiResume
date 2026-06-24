from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from .models import Job, JobStatus


@transaction.atomic
def create_job(*, recruiter, **fields) -> Job:
    skills = fields.pop("skill_requirements", [])
    job = Job.objects.create(company=recruiter.company, posted_by=recruiter, **fields)
    for sd in skills:
        job.skill_requirements.create(**sd)
    return job


@transaction.atomic
def publish_job(job: Job) -> Job:
    if job.status not in (JobStatus.DRAFT, JobStatus.PAUSED):
        raise ValueError(f"Cannot publish from status={job.status}")
    job.status = JobStatus.PUBLISHED
    job.published_at = timezone.now()
    job.save(update_fields=["status", "published_at"])
    return job


def close_job(job: Job) -> Job:
    job.status = JobStatus.CLOSED
    job.save(update_fields=["status"])
    return job
