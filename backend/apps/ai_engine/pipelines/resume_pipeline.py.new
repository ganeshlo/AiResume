"""Resume processing pipeline: extract → NER → embed.

PDF / DOCX libraries are imported lazily so the app starts even
without them installed.
"""
from __future__ import annotations

import logging
from io import BytesIO

from django.db import transaction

from apps.resumes.models import ParsedResume, Resume, ResumeEmbedding, ResumeStatus

from ..clients.embedding_client import embed_one
from ..clients.spacy_client import extract_entities, extract_skills

logger = logging.getLogger(__name__)


def process_resume(resume_id: str) -> None:
    """Full pipeline: download → text → parse → embed."""
    resume = Resume.objects.select_related("student").get(pk=resume_id)
    resume.status = ResumeStatus.PARSING
    resume.save(update_fields=["status"])

    try:
        text = _extract_text(resume)
        sections = _split_sections(text)
        skills = extract_skills(text)
        entities = extract_entities(text)

        with transaction.atomic():
            ParsedResume.objects.update_or_create(
                resume=resume,
                defaults={
                    "raw_text": text[:200_000],   # safety cap
                    "sections": {**sections, "entities": entities},
                    "extracted_skills": skills,
                },
            )

        embed_resume(resume_id)

        resume.status = ResumeStatus.PARSED
        resume.save(update_fields=["status"])
    except Exception:
        resume.status = ResumeStatus.FAILED
        resume.save(update_fields=["status"])
        logger.exception("resume.processing.failed", extra={"resume_id": resume_id})
        raise


def embed_resume(resume_id: str) -> None:
    """Compute and persist the resume embedding."""
    parsed = ParsedResume.objects.select_related("resume").get(resume_id=resume_id)
    text_for_embedding = _compose_embedding_text(parsed)

    vec = embed_one(text_for_embedding)
    ResumeEmbedding.objects.update_or_create(
        resume_id=resume_id,
        defaults={
            "model_name": "all-MiniLM-L6-v2",
            "embedding": vec,
        },
    )


# ── helpers ─────────────────────────────────────────────────────
def _extract_text(resume: Resume) -> str:
    if resume.mime_type == "application/pdf":
        from pdfminer.high_level import extract_text as pdf_extract_text  # lazy
        with resume.file.open("rb") as fp:
            buf = BytesIO(fp.read())
        return pdf_extract_text(buf)
    if "wordprocessingml" in (resume.mime_type or "") or resume.file.name.endswith(".docx"):
        import docx  # python-docx
        with resume.file.open("rb") as fp:
            doc = docx.Document(fp)
        return "\n".join(p.text for p in doc.paragraphs)
    return resume.file.read().decode("utf-8", errors="ignore")


def _split_sections(text: str) -> dict[str, str]:
    """Naive section splitter; production should use a fine-tuned segmenter or LLM fallback."""
    headers = ("summary", "experience", "education", "skills", "projects", "certifications")
    lower = text.lower()
    positions = sorted(((lower.find(h), h) for h in headers if h in lower), key=lambda x: x[0])
    sections: dict[str, str] = {}
    for i, (start, header) in enumerate(positions):
        end = positions[i + 1][0] if i + 1 < len(positions) else len(text)
        sections[header] = text[start:end].strip()
    return sections


def _compose_embedding_text(parsed: ParsedResume) -> str:
    """Concatenate the most semantically rich parts of the resume."""
    parts = [
        parsed.sections.get("summary", ""),
        parsed.sections.get("experience", "")[:3000],
        " ".join(parsed.extracted_skills),
        parsed.sections.get("projects", "")[:1500],
    ]
    return "\n".join(p for p in parts if p)
