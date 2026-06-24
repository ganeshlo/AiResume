"""Composite scoring strategies (Strategy pattern)."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from decimal import Decimal
from typing import Protocol

from django.conf import settings


@dataclass
class MatchBreakdown:
    semantic_similarity: float = 0.0
    skill_overlap: float = 0.0
    experience_match: float = 0.0
    education_match: float = 0.0
    location_match: float = 0.0
    final_score: float = 0.0
    extras: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return asdict(self)


class ScoringStrategy(Protocol):
    def score(self, *, student, job, semantic_similarity: float) -> MatchBreakdown: ...


class HybridStrategy:
    """
    Composite score: semantic similarity (pgvector) + rule-based signals.
    Weights are taken from AI_ENGINE.MATCH_WEIGHTS (overridable per company).
    """

    def __init__(self, weights: dict | None = None) -> None:
        self.weights = weights or settings.AI_ENGINE["MATCH_WEIGHTS"]

    def score(self, *, student, job, semantic_similarity: float) -> MatchBreakdown:
        skl = self._skill_overlap(student, job)
        exp = self._experience_match(student, job)
        edu = self._education_match(student, job)
        loc = self._location_match(student, job)

        w = self.weights
        final = (
            w["sem"] * semantic_similarity
            + w["skl"] * skl
            + w["exp"] * exp
            + w["edu"] * edu
            + w["loc"] * loc
        )
        return MatchBreakdown(semantic_similarity, skl, exp, edu, loc, round(final, 4))

    # ── helpers (pure, easily unit-tested) ────────────────────
    @staticmethod
    def _skill_overlap(student, job) -> float:
        student_skills = {s.skill_id for s in student.student_skills.all()}
        job_skills = {sr.skill_id for sr in job.skill_requirements.all()}
        if not job_skills:
            return 0.0
        intersection = student_skills & job_skills
        return len(intersection) / len(job_skills)

    @staticmethod
    def _experience_match(student, job) -> float:
        ys = float(student.years_experience or 0)
        lo = float(job.experience_min or 0)
        hi = float(job.experience_max or lo + 5)
        if ys < lo:
            return max(0.0, 1 - (lo - ys) / max(lo, 1))
        if ys > hi:
            return max(0.0, 1 - (ys - hi) / max(hi, 1))
        return 1.0

    @staticmethod
    def _education_match(student, job) -> float:  # noqa: ARG004
        return 1.0 if student.educations.exists() else 0.5

    @staticmethod
    def _location_match(student, job) -> float:
        if job.work_mode in ("REMOTE", "HYBRID"):
            return 1.0
        if not student.location or not job.location:
            return 0.5
        return 1.0 if student.location.lower() in job.location.lower() else 0.0


# Decimal coercion helper for DB persistence
def to_decimal(x: float) -> Decimal:
    return Decimal(f"{x:.4f}")
