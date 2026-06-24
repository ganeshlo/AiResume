from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.jobs.models import Job
from apps.resumes.models import Resume
from apps.students.models import StudentProfile
from core.mixins import BaseModel

from .constants import ApplicationStatus


class Application(BaseModel):
    student      = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="applications")
    job          = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")
    resume       = models.ForeignKey(Resume, on_delete=models.PROTECT, related_name="applications")
    cover_letter = models.TextField(blank=True)

    status          = models.CharField(max_length=12, choices=ApplicationStatus.choices, default=ApplicationStatus.APPLIED)
    score           = models.DecimalField(max_digits=5, decimal_places=4, null=True, blank=True)
    score_breakdown = models.JSONField(null=True, blank=True)

    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "applications"
        unique_together = ("student", "job")
        ordering = ("-applied_at",)
        indexes = [
            models.Index(fields=["job", "status", "-score"], name="idx_apps_job_status_score"),
            models.Index(fields=["student", "-applied_at"],  name="idx_apps_student_applied"),
        ]


class ApplicationStatusHistory(BaseModel):
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="status_history")
    from_status = models.CharField(max_length=12, choices=ApplicationStatus.choices, null=True, blank=True)
    to_status   = models.CharField(max_length=12, choices=ApplicationStatus.choices)
    changed_by  = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    note        = models.TextField(blank=True)
    changed_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "application_status_history"
        ordering = ("-changed_at",)


class InterviewSchedule(BaseModel):
    application      = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="interviews")
    round_name       = models.CharField(max_length=100, blank=True)
    scheduled_at     = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=60)
    mode             = models.CharField(max_length=20, blank=True)
    meeting_link     = models.URLField(max_length=500, blank=True)
    notes            = models.TextField(blank=True)

    class Meta:
        db_table = "interview_schedules"
        ordering = ("scheduled_at",)
