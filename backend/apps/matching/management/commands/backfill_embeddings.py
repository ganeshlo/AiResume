"""Backfill job + résumé embeddings so semantic matching works in any environment.

In production the embeddings are produced asynchronously by Celery workers using
Sentence-Transformers. That stack (torch + transformers) is intentionally *not*
installed in local/dev, so this command ships a dependency-free **signed
feature-hashing** embedder (bag-of-words → 384-d unit vector). Cosine similarity
between two such vectors is proportional to their shared vocabulary, which is
plenty to demo and test recruiter↔candidate ranking.

Examples
--------
    # Offline (default) — embed every job + primary résumé that lacks a vector
    python manage.py backfill_embeddings

    # Re-embed everything, primary + non-primary résumés
    python manage.py backfill_embeddings --force --all-resumes

    # Use the real Sentence-Transformers model (requires the ML extras)
    python manage.py backfill_embeddings --real
"""
from __future__ import annotations

import hashlib
import math
import re

from django.conf import settings
from django.core.management.base import BaseCommand

from apps.jobs.models import Job, JobEmbedding
from apps.resumes.models import Resume, ResumeEmbedding

DIM = 384
OFFLINE_MODEL = "hash-bow-384"
_TOKEN_RE = re.compile(r"[a-z0-9+#.]+")


# ── offline embedder ──────────────────────────────────────────
def _hash_embed(text: str) -> list[float]:
    """Deterministic signed feature-hashing embedding → L2-normalised 384-vector."""
    vec = [0.0] * DIM
    for tok in _TOKEN_RE.findall((text or "").lower()):
        if len(tok) < 2:
            continue
        h = int.from_bytes(hashlib.md5(tok.encode()).digest()[:8], "big")
        vec[h % DIM] += 1.0 if (h >> 7) & 1 else -1.0
    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0.0:
        vec[0] = 1.0
        return vec
    return [v / norm for v in vec]


# ── text builders ─────────────────────────────────────────────
def _job_text(job: Job) -> str:
    skills = [sr.skill.name for sr in job.skill_requirements.all()]
    return " ".join(filter(None, [
        job.title, job.description, job.responsibilities, job.requirements,
        getattr(job, "nice_to_have", "") or "", job.location, *skills,
    ]))


def _resume_text(resume: Resume) -> str:
    """Derive embeddable text from the owning student's profile.

    Dev résumés rarely have parsed text, so we lean on structured profile data
    (headline, summary, skills, experience titles, degrees) which is exactly the
    signal a recruiter search cares about.
    """
    sp = resume.student
    skills = [ss.skill.name for ss in sp.student_skills.all()]
    exps = [f"{e.title} {e.company_name}" for e in sp.experiences.all()[:6]]
    edus = [f"{e.degree} {e.field_of_study}" for e in sp.educations.all()[:3]]
    parts = [sp.headline, sp.summary, sp.location, *skills, *exps, *edus]

    parsed = getattr(resume, "parsed", None)
    raw = getattr(parsed, "raw_text", "") if parsed else ""
    if raw:
        parts.append(raw[:5000])
    return " ".join(filter(None, parts))


class Command(BaseCommand):
    help = "Backfill job and résumé embeddings (offline hash embedder by default)."

    def add_arguments(self, parser):
        parser.add_argument("--skip-jobs", action="store_true", help="Don't embed jobs.")
        parser.add_argument("--skip-resumes", action="store_true", help="Don't embed résumés.")
        parser.add_argument("--all-resumes", action="store_true",
                            help="Embed every résumé, not just primary ones.")
        parser.add_argument("--force", action="store_true",
                            help="Re-embed rows that already have an embedding.")
        parser.add_argument("--real", action="store_true",
                            help="Use the real Sentence-Transformers model instead of the offline embedder.")
        parser.add_argument("--limit", type=int, default=0, help="Cap rows processed per type (0 = no cap).")

    def handle(self, *args, **opts):
        embed, model_name = self._select_embedder(opts["real"])
        self.stdout.write(self.style.MIGRATE_HEADING(f"Embedder: {model_name}"))

        if not opts["skip_jobs"]:
            self._embed_jobs(embed, model_name, force=opts["force"], limit=opts["limit"])
        if not opts["skip_resumes"]:
            self._embed_resumes(
                embed, model_name,
                force=opts["force"], limit=opts["limit"], all_resumes=opts["all_resumes"],
            )
        self.stdout.write(self.style.SUCCESS("Backfill complete."))

    # ── embedder selection ────────────────────────────────────
    def _select_embedder(self, real: bool):
        if not real:
            return _hash_embed, OFFLINE_MODEL
        try:
            from apps.ai_engine.clients.embedding_client import embed_one
            embed_one("warmup")  # surface a missing-deps error early
            return embed_one, settings.AI_ENGINE["EMBEDDING_MODEL"]
        except Exception as exc:  # noqa: BLE001
            self.stderr.write(self.style.WARNING(
                f"--real unavailable ({exc}); falling back to offline embedder."
            ))
            return _hash_embed, OFFLINE_MODEL

    # ── jobs ──────────────────────────────────────────────────
    def _embed_jobs(self, embed, model_name, *, force: bool, limit: int):
        qs = Job.objects.prefetch_related("skill_requirements__skill").order_by("created_at")
        if not force:
            qs = qs.filter(embedding__isnull=True)
        if limit:
            qs = qs[:limit]

        done = 0
        for job in qs:
            JobEmbedding.objects.update_or_create(
                job=job, defaults={"model_name": model_name, "embedding": embed(_job_text(job))},
            )
            done += 1
        self.stdout.write(f"  jobs embedded: {done}")

    # ── résumés ───────────────────────────────────────────────
    def _embed_resumes(self, embed, model_name, *, force: bool, limit: int, all_resumes: bool):
        qs = (Resume.objects
              .select_related("student")
              .prefetch_related("student__student_skills__skill", "student__experiences", "student__educations")
              .order_by("created_at"))
        if not all_resumes:
            qs = qs.filter(is_primary=True)
        if not force:
            qs = qs.filter(embedding__isnull=True)
        if limit:
            qs = qs[:limit]

        done = 0
        for resume in qs:
            ResumeEmbedding.objects.update_or_create(
                resume=resume, defaults={"model_name": model_name, "embedding": embed(_resume_text(resume))},
            )
            done += 1
        self.stdout.write(f"  résumés embedded: {done}")
