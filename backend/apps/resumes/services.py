from __future__ import annotations

from django.db import transaction

from apps.students.models import StudentProfile

from .models import Resume, ResumeSource, ResumeStatus, ResumeTemplate


@transaction.atomic
def upload_resume(*, student: StudentProfile, file, is_primary: bool = False) -> Resume:
    if is_primary:
        Resume.objects.filter(student=student, is_primary=True).update(is_primary=False)

    last_version = (
        Resume.objects.filter(student=student).order_by("-version").values_list("version", flat=True).first()
    )
    resume = Resume.objects.create(
        student=student,
        file=file,
        file_name=file.name,
        mime_type=getattr(file, "content_type", "application/octet-stream"),
        size_bytes=file.size,
        version=(last_version or 0) + 1,
        is_primary=is_primary,
        status=ResumeStatus.UPLOADED,
        source=ResumeSource.UPLOADED,
    )

    # Fire-and-forget Celery pipeline
    from .tasks import parse_resume_task
    transaction.on_commit(lambda: parse_resume_task.delay(str(resume.id)))
    return resume


def set_primary(resume: Resume) -> Resume:
    with transaction.atomic():
        Resume.objects.filter(student=resume.student, is_primary=True).update(is_primary=False)
        resume.is_primary = True
        resume.save(update_fields=["is_primary"])
    return resume


# ─── Builder services ─────────────────────────────────────────────

DEFAULT_CONTENT = {
    "personal": {
        "full_name": "",
        "email":     "",
        "phone":     "",
        "location":  "",
        "headline":  "",
        "links":     [],   # [{"label":"LinkedIn","url":"..."}]
    },
    "summary":        "",
    "experience":     [],  # [{"company","role","start","end","location","bullets":[]}]
    "education":      [],  # [{"school","degree","field","start","end","gpa","details"}]
    "skills":         [],  # ["Python","React"]
    "projects":       [],  # [{"name","link","description","stack":[]}]
    "certifications": [],  # [{"name","issuer","year","url"}]
}


def _merge_content(payload: dict | None) -> dict:
    """Shallow-merge user payload over DEFAULT_CONTENT so the shape is always complete."""
    out = {**DEFAULT_CONTENT}
    if not payload:
        return out
    for k, default in DEFAULT_CONTENT.items():
        if k in payload:
            out[k] = payload[k] if payload[k] is not None else default
    return out


def _build_filename(content: dict, template: str) -> str:
    name = (content.get("personal", {}) or {}).get("full_name") or "resume"
    safe = "".join(ch for ch in name.lower() if ch.isalnum() or ch == "-") or "resume"
    return f"{safe}-{template.lower()}.pdf"


@transaction.atomic
def create_built_resume(*, student: StudentProfile, content: dict | None = None,
                        template: str = ResumeTemplate.CLASSIC, is_primary: bool = False) -> Resume:
    if is_primary:
        Resume.objects.filter(student=student, is_primary=True).update(is_primary=False)

    merged = _merge_content(content)
    last_version = (
        Resume.objects.filter(student=student).order_by("-version").values_list("version", flat=True).first()
    )

    return Resume.objects.create(
        student=student,
        file_name=_build_filename(merged, template),
        version=(last_version or 0) + 1,
        is_primary=is_primary,
        status=ResumeStatus.PARSED,   # built resumes are inherently structured
        source=ResumeSource.BUILT,
        template=template,
        content=merged,
    )


@transaction.atomic
def update_built_resume(*, resume: Resume, content: dict | None = None,
                        template: str | None = None) -> Resume:
    if resume.source != ResumeSource.BUILT:
        raise ValueError("Only built resumes can be edited via this endpoint.")

    if content is not None:
        merged = _merge_content({**resume.content, **content})
        resume.content = merged
        resume.file_name = _build_filename(merged, resume.template)
    if template:
        resume.template = template
        resume.file_name = _build_filename(resume.content, template)

    resume.save(update_fields=["content", "template", "file_name", "updated_at"])
    return resume
