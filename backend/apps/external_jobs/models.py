"""Persisted snapshot of an external job posting.

External listings are normally served live from cache (see ``services.aggregate``)
and are *not* stored. We persist a lightweight snapshot only for the postings we
notify students about, so a notification deep-link keeps working long after the
10-minute search cache has expired.
"""
from __future__ import annotations

from django.db import models

from core.mixins import BaseModel


class ExternalJobPosting(BaseModel):
    # Provider-prefixed stable id, e.g. "remotive:1234".
    external_id      = models.CharField(max_length=255, unique=True)
    source           = models.CharField(max_length=50)
    source_label     = models.CharField(max_length=100)

    title            = models.CharField(max_length=255)
    company          = models.CharField(max_length=255)
    company_logo     = models.URLField(max_length=1000, blank=True)
    location         = models.CharField(max_length=255, blank=True)
    is_remote        = models.BooleanField(default=False)
    country          = models.CharField(max_length=10, blank=True)
    employment_type  = models.CharField(max_length=20, blank=True)
    experience_level = models.CharField(max_length=20, blank=True)

    description_html = models.TextField(blank=True)
    tags             = models.JSONField(default=list, blank=True)

    salary_min       = models.FloatField(null=True, blank=True)
    salary_max       = models.FloatField(null=True, blank=True)
    salary_currency  = models.CharField(max_length=10, blank=True)

    apply_url        = models.URLField(max_length=1000)
    posted_at        = models.DateTimeField()

    class Meta:
        db_table = "external_job_postings"
        ordering = ("-posted_at",)
        indexes = [
            models.Index(fields=["-posted_at"], name="idx_xjob_posted"),
            models.Index(fields=["source"], name="idx_xjob_source"),
        ]

    def __str__(self) -> str:
        return f"{self.title} @ {self.company} ({self.source})"
