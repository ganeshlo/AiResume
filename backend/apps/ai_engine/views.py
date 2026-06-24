from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsRecruiter, IsStudent
from core.throttling import AIChatThrottle, AIEngineThrottle

from .exceptions import AIServiceUnavailable
from .services import (
    generate_chat_reply,
    generate_cover_letter,
    generate_jd,
    generate_resume_feedback,
)


class ResumeFeedbackView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]
    throttle_classes = [AIEngineThrottle]
    throttle_scope = "ai_engine"

    def post(self, request):
        resume_id = request.data.get("resume_id")
        target_role = request.data.get("target_role")
        if not resume_id:
            return Response({"detail": "resume_id required"},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            payload = generate_resume_feedback(
                resume_id=resume_id, target_role=target_role
            )
        except AIServiceUnavailable as exc:
            return Response({"detail": str(exc)},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(payload)


class JDGenerateView(APIView):
    permission_classes = [IsAuthenticated, IsRecruiter]
    throttle_classes = [AIEngineThrottle]
    throttle_scope = "ai_engine"

    def post(self, request):
        title = (request.data.get("title") or "").strip()
        if not title:
            return Response({"detail": "title is required"},
                            status=status.HTTP_400_BAD_REQUEST)

        # Default `company_name` to the requester's company if not provided.
        rp = getattr(request.user, "recruiter_profile", None)
        company_name = (
            request.data.get("company_name")
            or (rp.company.name if rp and rp.company_id else "")
        )

        try:
            payload = generate_jd(
                title=title,
                seniority=request.data.get("seniority", "Mid"),
                must_have=list(request.data.get("must_have") or []),
                nice_to_have=list(request.data.get("nice_to_have") or []),
                location=request.data.get("location", "Remote"),
                employment_type=request.data.get("employment_type", "FULL_TIME"),
                company_name=company_name,
            )
        except AIServiceUnavailable as exc:
            return Response({"detail": str(exc)},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(payload, status=status.HTTP_200_OK)


class CoverLetterView(APIView):
    """Draft a tailored cover letter for a student applying to a job.

    Body: ``{"job_id": uuid, "resume_id"?: uuid, "tone"?: str}``.
    The candidate context (name, summary, skills) is assembled server-side
    from the authenticated student's profile and an optional parsed résumé.
    """
    permission_classes = [IsAuthenticated, IsStudent]
    throttle_classes = [AIEngineThrottle]
    throttle_scope = "ai_engine"

    def post(self, request):
        from apps.jobs.models import Job

        job_id = request.data.get("job_id")
        if not job_id:
            return Response({"detail": "job_id is required"},
                            status=status.HTTP_400_BAD_REQUEST)

        job = (
            Job.objects.select_related("company")
            .filter(pk=job_id)
            .first()
        )
        if job is None:
            return Response({"detail": "Job not found"},
                            status=status.HTTP_404_NOT_FOUND)

        candidate_name, candidate_summary, candidate_skills = self._candidate_context(
            request.user, request.data.get("resume_id"),
        )

        try:
            payload = generate_cover_letter(
                job_title=job.title,
                company_name=getattr(job.company, "name", "") or "",
                job_description=job.description or "",
                candidate_name=candidate_name,
                candidate_summary=candidate_summary,
                candidate_skills=candidate_skills,
                tone=request.data.get("tone", "professional"),
            )
        except AIServiceUnavailable as exc:
            return Response({"detail": str(exc)},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(payload, status=status.HTTP_200_OK)

    @staticmethod
    def _candidate_context(user, resume_id):
        """Best-effort name / summary / skills for the requesting student."""
        name, summary, skills = "", "", []

        profile = getattr(user, "student_profile", None)
        if profile is not None:
            name = f"{profile.first_name} {profile.last_name}".strip()
            summary = profile.headline or profile.summary or ""
            try:
                skills = [
                    ss.skill.name
                    for ss in profile.student_skills.select_related("skill").all()
                    if ss.skill_id
                ]
            except Exception:  # noqa: BLE001 — context is best-effort
                skills = []

        # Fall back to the email local-part when no profile name is set.
        if not name:
            name = (getattr(user, "email", "") or "").split("@")[0]

        # Prefer richer skills extracted from a parsed résumé when available.
        try:
            from apps.resumes.models import ParsedResume
            qs = ParsedResume.objects.filter(resume__student__user=user)
            if resume_id:
                qs = qs.filter(resume_id=resume_id)
            parsed = qs.order_by("-created_at").first()
            if parsed and parsed.extracted_skills:
                skills = list(parsed.extracted_skills) or skills
        except Exception:  # noqa: BLE001 — context is best-effort
            pass

        return name, summary, skills


class ChatView(APIView):
    """Floating in-app assistant chatbot.

    Body: ``{"messages": [{"role": "user"|"assistant", "content": str}, ...]}``
    or a single ``{"message": str}``. Returns ``{"reply": str, "_fake": bool}``.
    """
    permission_classes = [IsAuthenticated]
    throttle_classes = [AIChatThrottle]
    throttle_scope = "ai_chat"

    MAX_MESSAGES = 20
    MAX_CHARS = 2000

    def post(self, request):
        messages = request.data.get("messages")
        if not isinstance(messages, list):
            single = (request.data.get("message") or "").strip()
            messages = [{"role": "user", "content": single}] if single else []

        # Sanitise: keep only valid turns, clamp length, cap history.
        clean = []
        for m in messages[-self.MAX_MESSAGES:]:
            if not isinstance(m, dict):
                continue
            role = "assistant" if m.get("role") == "assistant" else "user"
            content = str(m.get("content") or "").strip()[: self.MAX_CHARS]
            if content:
                clean.append({"role": role, "content": content})

        if not clean or clean[-1]["role"] != "user":
            return Response({"detail": "A user message is required."},
                            status=status.HTTP_400_BAD_REQUEST)

        try:
            payload = generate_chat_reply(
                messages=clean,
                user_role=getattr(request.user, "role", None),
            )
        except AIServiceUnavailable as exc:
            return Response({"detail": str(exc)},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(payload, status=status.HTTP_200_OK)
