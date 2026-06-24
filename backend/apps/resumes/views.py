from __future__ import annotations

from django.http import HttpResponse
from django.template.loader import render_to_string
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.permissions import IsOwner, IsStudent
from core.throttling import ResumeUploadThrottle

from .models import Resume, ResumeSource, ResumeTemplate
from .serializers import (
    BuiltResumeWriteSerializer,
    ParsedResumeSerializer,
    ResumeSerializer,
    ResumeUploadSerializer,
)
from .services import create_built_resume, set_primary, update_built_resume, upload_resume


# ── Template registry surfaced to the SPA so the picker stays in sync ──
TEMPLATE_REGISTRY = [
    {"id": ResumeTemplate.CLASSIC, "name": "Classic",
     "description": "Traditional serif layout, hiring-manager friendly.",
     "accent": "#1f3a8a"},
    {"id": ResumeTemplate.MODERN,  "name": "Modern",
     "description": "Two-column with sidebar, great for tech roles.",
     "accent": "#0d9488"},
    {"id": ResumeTemplate.MINIMAL, "name": "Minimal",
     "description": "Clean single-column, lots of whitespace.",
     "accent": "#111827"},
]


class ResumeViewSet(viewsets.ModelViewSet):
    """
    Endpoints:
      GET    /resumes/                       list own resumes
      POST   /resumes/                       upload (multipart)
      POST   /resumes/build/                 create a BUILT resume from JSON
      GET    /resumes/templates/             list available templates (auth required)
      GET    /resumes/{id}/                  detail
      PATCH  /resumes/{id}/                  update content/template (BUILT only)
      DELETE /resumes/{id}/                  delete
      POST   /resumes/{id}/set-primary/
      GET    /resumes/{id}/parsed/
      POST   /resumes/{id}/feedback/         AI feedback
      GET    /resumes/{id}/render/?format=html  render BUILT resume to HTML
    """
    permission_classes = [IsAuthenticated, IsStudent, IsOwner]
    queryset = Resume.objects.all()
    parser_classes = (MultiPartParser, FormParser, JSONParser)

    def get_queryset(self):
        return self.queryset.filter(student__user=self.request.user)

    def get_serializer_class(self):
        if self.action == "create":
            return ResumeUploadSerializer
        if self.action in ("build", "partial_update", "update"):
            return BuiltResumeWriteSerializer
        return ResumeSerializer

    def get_throttles(self):
        if self.action == "create":
            return [ResumeUploadThrottle()]
        return super().get_throttles()

    # ── Upload (multipart) ─────────────────────────────────────────
    def create(self, request, *args, **kwargs):
        serializer = ResumeUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resume = upload_resume(
            student=request.user.student_profile,
            file=serializer.validated_data["file"],
            is_primary=serializer.validated_data.get("is_primary", False),
        )
        return Response(ResumeSerializer(resume).data, status=status.HTTP_201_CREATED)

    # ── Builder: create ───────────────────────────────────────────
    @action(detail=False, methods=["post"], url_path="build")
    def build(self, request):
        serializer = BuiltResumeWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resume = create_built_resume(
            student=request.user.student_profile,
            content=serializer.validated_data.get("content"),
            template=serializer.validated_data.get("template", ResumeTemplate.CLASSIC),
            is_primary=serializer.validated_data.get("is_primary", False),
        )
        return Response(ResumeSerializer(resume).data, status=status.HTTP_201_CREATED)

    # ── Builder: update (PATCH) ───────────────────────────────────
    def partial_update(self, request, *args, **kwargs):
        resume = self.get_object()
        if resume.source != ResumeSource.BUILT:
            return Response(
                {"detail": "Only built resumes can be edited; uploaded resumes are immutable."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = BuiltResumeWriteSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        resume = update_built_resume(
            resume=resume,
            content=serializer.validated_data.get("content"),
            template=serializer.validated_data.get("template"),
        )
        if "is_primary" in serializer.validated_data and serializer.validated_data["is_primary"]:
            set_primary(resume)
        return Response(ResumeSerializer(resume).data)

    # We don't want to support full PUT — it's PATCH or nothing for built resumes.
    def update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return self.partial_update(request, *args, **kwargs)

    # ── Templates registry ────────────────────────────────────────
    @action(detail=False, methods=["get"], url_path="templates",
            permission_classes=[IsAuthenticated])
    def templates(self, request):
        return Response(TEMPLATE_REGISTRY)

    # ── Set primary ───────────────────────────────────────────────
    @action(detail=True, methods=["post"], url_path="set-primary")
    def set_primary(self, request, pk=None):
        resume = self.get_object()
        set_primary(resume)
        return Response(ResumeSerializer(resume).data)

    # ── Parsed sections (for uploads) ─────────────────────────────
    @action(detail=True, methods=["get"], url_path="parsed")
    def parsed(self, request, pk=None):
        resume = self.get_object()
        if not hasattr(resume, "parsed"):
            return Response({"detail": "Not yet parsed."}, status=status.HTTP_404_NOT_FOUND)
        return Response(ParsedResumeSerializer(resume.parsed).data)

    # ── AI feedback ───────────────────────────────────────────────
    @action(detail=True, methods=["post"], url_path="feedback")
    def feedback(self, request, pk=None):
        resume = self.get_object()
        from apps.ai_engine.services.ai_service import generate_resume_feedback
        payload = generate_resume_feedback(
            resume_id=str(resume.id),
            target_role=request.data.get("target_role"),
        )
        return Response(payload)

    # ── Render BUILT resume to HTML (printable) ───────────────────
    @action(detail=True, methods=["get"], url_path="render")
    def render(self, request, pk=None):
        resume = self.get_object()
        if resume.source != ResumeSource.BUILT:
            return Response(
                {"detail": "Only built resumes can be rendered; uploaded ones have their own file."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        template_name = f"resumes/builder/{resume.template.lower()}.html"
        html = render_to_string(template_name, {
            "resume":   resume,
            "content":  resume.content or {},
            "personal": (resume.content or {}).get("personal") or {},
            "accent":   _accent_for(resume.template),
        })
        # `?format=html` (default) returns inline HTML for iframe preview.
        return HttpResponse(html, content_type="text/html; charset=utf-8")


def _accent_for(template: str) -> str:
    for t in TEMPLATE_REGISTRY:
        if t["id"] == template:
            return t["accent"]
    return "#1f3a8a"

