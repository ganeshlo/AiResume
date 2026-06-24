"""Student-domain business logic."""
from __future__ import annotations

from django.db import transaction

from .models import StudentProfile


@transaction.atomic
def update_profile(*, profile: StudentProfile, **fields) -> StudentProfile:
    for key, value in fields.items():
        setattr(profile, key, value)
    profile.save()
    return profile


def compute_dashboard(profile: StudentProfile) -> dict:
    """Aggregate dashboard KPIs for the student.

    The keys cover both the names emitted in the docs (`total_applications`,
    `profile_completion_pct`) **and** the names the SPA currently reads
    (`applications_count`, `profile_completion`), so the same payload powers
    every consumer without further translation.
    """
    from apps.applications.models import Application
    from apps.matching.services import top_jobs_for_student
    from apps.resumes.models import Resume

    apps_qs = Application.objects.filter(student=profile)

    total_applications  = apps_qs.count()
    active_applications = apps_qs.exclude(status__in=["REJECTED", "WITHDRAWN", "HIRED"]).count()
    shortlisted = apps_qs.filter(status="SHORTLISTED").count()
    interviews  = apps_qs.filter(status="INTERVIEW").count()
    offers      = apps_qs.filter(status="OFFER").count()
    resumes     = Resume.objects.filter(student=profile).count()
    completion  = _profile_completion(profile)

    # Recommendations are lazy-loaded; we only need the COUNT here so we cap
    # at a small number to avoid heavy pgvector work on every dashboard hit.
    try:
        recs_count = len(top_jobs_for_student(profile, limit=10))
    except Exception:  # noqa: BLE001 — pgvector might not have data yet
        recs_count = 0

    return {
        # canonical names
        "total_applications":     total_applications,
        "active_applications":    active_applications,
        "shortlisted":            shortlisted,
        "interviews":             interviews,
        "offers":                 offers,
        "resumes_uploaded":       resumes,
        "profile_completion_pct": completion,
        # frontend aliases
        "applications_count":     total_applications,
        "resumes_count":          resumes,
        "recommendations_count":  recs_count,
        "profile_completion":     completion,
    }


def _profile_completion(p: StudentProfile) -> int:
    fields = [p.headline, p.summary, p.phone, p.location, p.avatar_url]
    relations = [p.educations.exists(), p.experiences.exists(), p.student_skills.exists()]
    filled = sum(bool(f) for f in fields) + sum(relations)
    total = len(fields) + len(relations)
    return int((filled / total) * 100)
