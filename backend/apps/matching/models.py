from __future__ import annotations

from django.db import models

from apps.jobs.models import Job
from apps.students.models import StudentProfile
from core.mixins import BaseModel


class MatchScore(BaseModel):
    student   = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="match_scores")
    job       = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="match_scores")
    score     = models.DecimalField(max_digits=5, decimal_places=4)
    breakdown = models.JSONField()
    model_version = models.CharField(max_length=50)
    computed_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "match_scores"
        unique_together = ("student", "job", "model_version")
        indexes = [
            models.Index(fields=["job", "-score"], name="idx_match_job_score"),
            models.Index(fields=["student", "-score"], name="idx_match_student_score"),
        ]
