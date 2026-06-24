"""Matching public service."""
from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db.models import F
from pgvector.django import CosineDistance

from apps.jobs.models import Job
from apps.resumes.models import ResumeEmbedding
from apps.students.models import StudentProfile

from .models import MatchScore
from .scoring_strategies import HybridStrategy, to_decimal


def _model_version() -> str:
    return f"hybrid@{settings.AI_ENGINE['EMBEDDING_MODEL']}"


def score_pair(*, student: StudentProfile, job: Job) -> MatchScore:
    """Compute and persist a MatchScore for (student, job)."""
    # Look up resume embedding & job embedding
    resume_emb = (
        ResumeEmbedding.objects.filter(resume__student=student, resume__is_primary=True).first()
    )
    job_emb = getattr(job, "embedding", None)
    if not resume_emb or not job_emb:
        # Fall back to a low-confidence score
        breakdown = HybridStrategy().score(student=student, job=job, semantic_similarity=0.0)
    else:
        sim = 1 - _cosine_distance(resume_emb.embedding, job_emb.embedding)
        breakdown = HybridStrategy().score(student=student, job=job, semantic_similarity=sim)

    obj, _ = MatchScore.objects.update_or_create(
        student=student, job=job, model_version=_model_version(),
        defaults={"score": to_decimal(breakdown.final_score), "breakdown": breakdown.as_dict()},
    )
    return obj


def top_candidates_for_job(job: Job, limit: int = 50) -> list[dict]:
    """Return ranked candidates for a job — semantic prefilter + composite re-rank.

    Every row carries a transparent score *breakdown* (semantic / skills /
    experience / education / location) plus light profile detail, so the
    recruiter UI can render a bias-aware ranking in one round-trip.
    """
    if not hasattr(job, "embedding"):
        return []

    topk = settings.AI_ENGINE["MATCH_TOPK_CANDIDATES"]
    semantic = list(
        ResumeEmbedding.objects
        .filter(resume__is_primary=True)
        .annotate(distance=CosineDistance("embedding", job.embedding.embedding))
        .order_by("distance")
        .values("resume__student_id", "resume_id", "distance")[:topk]
    )
    if not semantic:
        return []

    student_ids = [row["resume__student_id"] for row in semantic]
    students = (
        StudentProfile.objects
        .filter(id__in=student_ids)
        .prefetch_related("student_skills__skill", "educations")
        .in_bulk()
    )
    primary_resume = {row["resume__student_id"]: row["resume_id"] for row in semantic}

    # Which of these candidates already applied to this job?
    from apps.applications.models import Application
    applied = set(
        Application.objects
        .filter(job=job, student_id__in=student_ids)
        .values_list("student_id", flat=True)
    )

    out: list[dict] = []
    for row in semantic:
        st = students.get(row["resume__student_id"])
        if not st:
            continue
        sim = 1 - float(row["distance"])
        breakdown = HybridStrategy().score(student=st, job=job, semantic_similarity=sim)

        skills = [ss.skill.name for ss in st.student_skills.all()][:10]
        educs = list(st.educations.all())
        education = None
        if educs:
            e = educs[0]
            education = " · ".join(filter(None, [e.degree, e.institution]))
        rid = primary_resume.get(st.id)

        out.append({
            "student_id":       str(st.id),
            "first_name":       st.first_name,
            "last_name":        st.last_name,
            "headline":         st.headline,
            "location":         st.location,
            "years_experience": float(st.years_experience or 0),
            "avatar_url":       st.avatar_url,
            "skills":           skills,
            "education":        education,
            "applied":          st.id in applied,
            "resume_id":        str(rid) if rid else None,
            "score":            breakdown.final_score,
            "breakdown":        breakdown.as_dict(),
        })
    out.sort(key=lambda x: x["score"], reverse=True)
    return out[:limit]


def top_jobs_for_student(student: StudentProfile, limit: int = 20) -> list[dict]:
    """Return ranked open jobs for a student."""
    emb = (
        ResumeEmbedding.objects
        .filter(resume__student=student, resume__is_primary=True)
        .first()
    )
    if not emb:
        return []

    from apps.jobs.models import JobEmbedding, JobStatus

    nearest = (
        JobEmbedding.objects
        .filter(job__status=JobStatus.PUBLISHED)
        .annotate(distance=CosineDistance("embedding", emb.embedding))
        .order_by("distance")[:limit]
        .select_related("job", "job__company")
    )

    out: list[dict] = []
    for je in nearest:
        sim = 1 - float(je.distance)
        breakdown = HybridStrategy().score(student=student, job=je.job, semantic_similarity=sim)
        out.append({
            "job_id":    str(je.job.id),
            "title":     je.job.title,
            "company":   je.job.company.name,
            "location":  je.job.location,
            "score":     breakdown.final_score,
            "breakdown": breakdown.as_dict(),
        })
    return out


def _cosine_distance(a, b) -> float:
    """pgvector vectors come back as numpy arrays — handle both."""
    import numpy as np
    a, b = np.asarray(a), np.asarray(b)
    return float(1 - (a @ b) / (np.linalg.norm(a) * np.linalg.norm(b)))
