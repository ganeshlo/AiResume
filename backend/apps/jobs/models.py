from __future__ import annotations

from django.db import models
from pgvector.django import HnswIndex, VectorField

from apps.recruiters.models import Company, RecruiterProfile
from apps.students.models import Skill
from core.mixins import BaseModel


class JobStatus(models.TextChoices):
    DRAFT     = "DRAFT",     "Draft"
    PUBLISHED = "PUBLISHED", "Published"
    PAUSED    = "PAUSED",    "Paused"
    CLOSED    = "CLOSED",    "Closed"
    ARCHIVED  = "ARCHIVED",  "Archived"


class JobType(models.TextChoices):
    FULL_TIME  = "FULL_TIME",  "Full-time"
    PART_TIME  = "PART_TIME",  "Part-time"
    INTERNSHIP = "INTERNSHIP", "Internship"
    CONTRACT   = "CONTRACT",   "Contract"


class WorkMode(models.TextChoices):
    ONSITE = "ONSITE", "Onsite"
    REMOTE = "REMOTE", "Remote"
    HYBRID = "HYBRID", "Hybrid"


class Job(BaseModel):
    company   = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="jobs")
    posted_by = models.ForeignKey(RecruiterProfile, on_delete=models.PROTECT, related_name="posted_jobs")

    title            = models.CharField(max_length=255)
    description      = models.TextField()
    responsibilities = models.TextField(blank=True)
    requirements     = models.TextField(blank=True)

    location       = models.CharField(max_length=255, blank=True)
    work_mode      = models.CharField(max_length=10, choices=WorkMode.choices, default=WorkMode.ONSITE)
    job_type       = models.CharField(max_length=15, choices=JobType.choices, default=JobType.FULL_TIME)
    experience_min = models.DecimalField(max_digits=4, decimal_places=1, default=0)
    experience_max = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)

    salary_min = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    salary_max = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    currency   = models.CharField(max_length=3, default="USD")

    status       = models.CharField(max_length=10, choices=JobStatus.choices, default=JobStatus.DRAFT)
    published_at = models.DateTimeField(null=True, blank=True)
    closes_at    = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "jobs"
        ordering = ("-published_at", "-created_at")
        indexes = [
            models.Index(fields=["status", "-published_at"], name="idx_jobs_status_published"),
        ]

    def __str__(self) -> str:
        return f"{self.title} @ {self.company.name}"


class JobSkillRequirement(models.Model):
    job         = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="skill_requirements")
    skill       = models.ForeignKey(Skill, on_delete=models.CASCADE)
    weight      = models.DecimalField(max_digits=3, decimal_places=2, default=1.0)
    is_required = models.BooleanField(default=True)

    class Meta:
        db_table = "job_skill_requirements"
        unique_together = ("job", "skill")


class JobEmbedding(BaseModel):
    job = models.OneToOneField(Job, on_delete=models.CASCADE, related_name="embedding")
    model_name = models.CharField(max_length=100)
    embedding  = VectorField(dimensions=384)

    class Meta:
        db_table = "job_embeddings"
        indexes = [
            HnswIndex(
                name="idx_job_embedding_hnsw",
                fields=["embedding"],
                m=16,
                ef_construction=64,
                opclasses=["vector_cosine_ops"],
            ),
        ]
