"""Student engagement models: bookmarked jobs and saved-search alerts.

FKs use string references (`"jobs.Job"`, `"external_jobs.ExternalJobPosting"`)
so this app doesn't import those modules at load time — `apps.jobs` already
imports `apps.students`, and a hard import here would create a cycle.
"""
from __future__ import annotations

from django.db import models

from core.mixins import BaseModel


class SavedJob(BaseModel):
    """A student bookmark for either an internal job or an external posting."""
    student  = models.ForeignKey(
        "students.StudentProfile", on_delete=models.CASCADE, related_name="saved_jobs",
    )
    job      = models.ForeignKey(
        "jobs.Job", on_delete=models.CASCADE, null=True, blank=True, related_name="saved_by",
    )
    external = models.ForeignKey(
        "external_jobs.ExternalJobPosting", on_delete=models.CASCADE,
        null=True, blank=True, related_name="saved_by",
    )

    class Meta:
        db_table = "saved_jobs"
        ordering = ("-created_at",)
        constraints = [
            models.CheckConstraint(
                check=models.Q(job__isnull=False) | models.Q(external__isnull=False),
                name="savedjob_target_present",
            ),
            models.UniqueConstraint(
                fields=["student", "job"], condition=models.Q(job__isnull=False),
                name="uniq_saved_internal",
            ),
            models.UniqueConstraint(
                fields=["student", "external"], condition=models.Q(external__isnull=False),
                name="uniq_saved_external",
            ),
        ]

    def __str__(self) -> str:
        return f"SavedJob(student={self.student_id}, target={self.job_id or self.external_id})"


class JobAlert(BaseModel):
    """A saved search. When a new job matches, the student is notified."""
    student          = models.ForeignKey(
        "students.StudentProfile", on_delete=models.CASCADE, related_name="job_alerts",
    )
    name             = models.CharField(max_length=120, blank=True)
    keywords         = models.CharField(max_length=255, blank=True)
    location         = models.CharField(max_length=255, blank=True)
    employment_type  = models.CharField(max_length=20, blank=True)
    experience_level = models.CharField(max_length=20, blank=True)
    remote_only      = models.BooleanField(default=False)
    sources          = models.CharField(max_length=10, default="all")  # all | internal | external
    is_active        = models.BooleanField(default=True)
    last_matched_at  = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "job_alerts"
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return self.name or self.keywords or f"Alert {self.id}"
