from __future__ import annotations

from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.constants import UserRole
from core.permissions import IsRecruiter, IsStudent

from .models import Application, InterviewSchedule
from .serializers import (
    ApplicationSerializer,
    ApplicationStatusChangeSerializer,
    ApplicationStatusHistorySerializer,
    InterviewSerializer,
)
from .services import NoResumeOnFile, change_status, create_application, schedule_interview, withdraw


class ApplicationViewSet(viewsets.ModelViewSet):
    """
    Endpoints differ by role:
      STUDENT  → list/create own applications, withdraw
      RECRUITER→ list applications for own jobs, change status
    """
    queryset = (
        Application.objects
        .select_related(
            "student", "student__user",
            "job", "job__company",
            "resume",
        )
        .order_by("-applied_at")
    )
    serializer_class = ApplicationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == UserRole.STUDENT:
            return qs.filter(student__user=user)
        if user.role == UserRole.RECRUITER:
            rp = getattr(user, "recruiter_profile", None)
            if not rp:
                return qs.none()
            return qs.filter(job__company=rp.company)
        return qs

    def get_permissions(self):
        if self.action == "create":
            return [IsAuthenticated(), IsStudent()]
        if self.action == "change_status":
            return [IsAuthenticated(), IsRecruiter()]
        return super().get_permissions()

    def create(self, request, *args, **kwargs):
        from apps.jobs.models import Job
        from apps.resumes.models import Resume

        # Accept both the new `job_id`/`resume_id` keys AND the legacy `job`/`resume`.
        job_id    = request.data.get("job_id")    or request.data.get("job")
        resume_id = request.data.get("resume_id") or request.data.get("resume")
        if not job_id:
            raise ValidationError({"job": "This field is required."})

        try:
            job = Job.objects.get(pk=job_id)
        except Job.DoesNotExist as exc:
            raise NotFound("Job not found.") from exc

        resume = None
        if resume_id:
            try:
                resume = Resume.objects.get(pk=resume_id, student__user=request.user)
            except Resume.DoesNotExist as exc:
                raise NotFound("Resume not found.") from exc

        try:
            app = create_application(
                student=request.user.student_profile,
                job=job, resume=resume,
                cover_letter=request.data.get("cover_letter", ""),
            )
        except NoResumeOnFile as exc:
            raise ValidationError({"resume": str(exc)}) from exc
        except ValueError as exc:
            raise ValidationError({"detail": str(exc)}) from exc

        return Response(
            ApplicationSerializer(self.get_queryset().get(pk=app.pk)).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="withdraw")
    def withdraw(self, request, pk=None):
        app = withdraw(self.get_object(), actor=request.user)
        return Response(ApplicationSerializer(app).data)

    @action(detail=True, methods=["patch"], url_path="status")
    def change_status(self, request, pk=None):
        serializer = ApplicationStatusChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            app = change_status(
                application=self.get_object(),
                to_status=serializer.validated_data["to_status"],
                actor=request.user,
                note=serializer.validated_data.get("note", ""),
            )
        except ValueError as exc:
            raise ValidationError({"to_status": str(exc)}) from exc
        return Response(ApplicationSerializer(app).data)

    @action(detail=True, methods=["get"], url_path="history")
    def history(self, request, pk=None):
        qs = self.get_object().status_history.all()
        return Response(ApplicationStatusHistorySerializer(qs, many=True).data)

    @action(detail=True, methods=["get", "post"], url_path="interviews")
    def interviews(self, request, pk=None):
        """List interviews for an application, or (recruiter) schedule a new one."""
        application = self.get_object()
        if request.method == "POST":
            if request.user.role != UserRole.RECRUITER:
                raise PermissionDenied("Only recruiters can schedule interviews.")
            serializer = InterviewSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            interview = schedule_interview(
                application=application, actor=request.user, **serializer.validated_data,
            )
            return Response(InterviewSerializer(interview).data, status=status.HTTP_201_CREATED)

        qs = application.interviews.select_related(
            "application__job__company", "application__student",
        )
        return Response(InterviewSerializer(qs, many=True).data)

    @action(detail=False, methods=["get"], url_path="interviews/upcoming")
    def upcoming_interviews(self, request):
        """Upcoming interviews for the current user (scoped by role)."""
        qs = (
            InterviewSchedule.objects
            .filter(application__in=self.get_queryset(), scheduled_at__gte=timezone.now())
            .select_related("application__job__company", "application__student")
            .order_by("scheduled_at")
        )
        return Response(InterviewSerializer(qs, many=True).data)
