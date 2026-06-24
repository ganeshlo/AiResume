from __future__ import annotations

from django.db import models
from pgvector.django import HnswIndex, VectorField

from apps.students.models import StudentProfile
from core.mixins import BaseModel


class ResumeStatus(models.TextChoices):
    UPLOADED = "UPLOADED", "Uploaded"
    PARSING  = "PARSING",  "Parsing"
    PARSED   = "PARSED",   "Parsed"
    FAILED   = "FAILED",   "Failed"


class ResumeSource(models.TextChoices):
    UPLOADED = "UPLOADED", "Uploaded"   # PDF/DOCX uploaded by the student
    BUILT    = "BUILT",    "Built"      # Created in-app via the builder


class ResumeTemplate(models.TextChoices):
    CLASSIC = "CLASSIC", "Classic"
    MODERN  = "MODERN",  "Modern"
    MINIMAL = "MINIMAL", "Minimal"


def resume_upload_path(instance: "Resume", filename: str) -> str:
    return f"resumes/{instance.student_id}/{instance.id}/{filename}"


class Resume(BaseModel):
    student     = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="resumes")
    # file is optional now — built resumes don't need an uploaded file
    file        = models.FileField(upload_to=resume_upload_path, max_length=500, blank=True, null=True)
    file_name   = models.CharField(max_length=255)
    mime_type   = models.CharField(max_length=100, blank=True, default="")
    size_bytes  = models.BigIntegerField(default=0)
    version     = models.PositiveIntegerField(default=1)
    is_primary  = models.BooleanField(default=False)
    status      = models.CharField(max_length=10, choices=ResumeStatus.choices, default=ResumeStatus.UPLOADED)

    # Builder fields
    source      = models.CharField(max_length=10, choices=ResumeSource.choices, default=ResumeSource.UPLOADED)
    template    = models.CharField(max_length=20, choices=ResumeTemplate.choices, default=ResumeTemplate.CLASSIC)
    content     = models.JSONField(default=dict, blank=True)
    """Structured content for built resumes. Shape:
       {
         "personal": {"full_name":..., "email":..., "phone":..., "location":..., "links":[{"label","url"}]},
         "summary":  "...",
         "experience":[{"company","role","start","end","location","bullets":[...]}],
         "education":[{"school","degree","start","end","location","details"}],
         "skills":   ["Python","React",...],
         "projects": [{"name","link","description"}],
         "certifications":[{"name","issuer","year"}],
       }
    """

    class Meta:
        db_table = "resumes"
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=["student"], condition=models.Q(is_primary=True),
                name="uniq_primary_resume_per_student",
            ),
        ]


class ParsedResume(BaseModel):
    resume = models.OneToOneField(Resume, on_delete=models.CASCADE, related_name="parsed")
    raw_text         = models.TextField()
    sections         = models.JSONField(default=dict)
    extracted_skills = models.JSONField(default=list)
    parsed_at        = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "parsed_resumes"


class ResumeEmbedding(BaseModel):
    resume = models.OneToOneField(Resume, on_delete=models.CASCADE, related_name="embedding")
    model_name = models.CharField(max_length=100)
    embedding  = VectorField(dimensions=384)

    class Meta:
        db_table = "resume_embeddings"
        indexes = [
            HnswIndex(
                name="idx_resume_embedding_hnsw",
                fields=["embedding"],
                m=16,
                ef_construction=64,
                opclasses=["vector_cosine_ops"],
            ),
        ]
