from __future__ import annotations

from django.db.models import Count
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from apps.accounts.constants import UserRole
from core.permissions import IsRecruiter, IsRecruiterOfJob

from .filters import JobFilter
from .models import Job, JobStatus
from .serializers import JobReadSerializer, JobWriteSerializer
from .services import close_job, create_job, publish_job


class JobViewSet(viewsets.ModelViewSet):
    queryset = (
        Job.objects
        .select_related("company", "posted_by")
        .prefetch_related("skill_requirements__skill")
        .annotate(applications_count_annot=Count("applications"))
    )
    permission_classes = [IsAuthenticatedOrReadOnly]
    filterset_class = JobFilter
    search_fields = ("title", "description", "company__name", "location")
    ordering_fields = ("created_at", "published_at", "salary_min", "salary_max")
    ordering = ("-published_at",)

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user

        # `?mine=true` — recruiters viewing their own posts (any status).
        if user.is_authenticated and str(self.request.query_params.get("mine", "")).lower() in {"1", "true"}:
            if user.role == UserRole.RECRUITER and hasattr(user, "recruiter_profile"):
                return qs.filter(company=user.recruiter_profile.company)
            return qs.none()

        # Public visitors only see published jobs
        if not user.is_authenticated:
            return qs.filter(status=JobStatus.PUBLISHED)

        # Students only see published jobs by default
        if user.role == UserRole.STUDENT:
            return qs.filter(status=JobStatus.PUBLISHED)

        return qs

    def get_serializer_class(self):
        return JobReadSerializer if self.action in ("list", "retrieve") else JobWriteSerializer

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy", "publish", "close"):
            return [IsAuthenticated(), IsRecruiter()]
        return super().get_permissions()

    def perform_create(self, serializer):
        recruiter = self.request.user.recruiter_profile
        job = create_job(recruiter=recruiter, **serializer.validated_data)
        serializer.instance = job

    # The Read serializer is more useful to return after a write.
    def create(self, request, *args, **kwargs):
        write = self.get_serializer(data=request.data)
        write.is_valid(raise_exception=True)
        self.perform_create(write)
        return Response(JobReadSerializer(write.instance).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="publish")
    def publish(self, request, pk=None):
        job = publish_job(self.get_object())
        return Response(JobReadSerializer(job).data)

    @action(detail=True, methods=["post"], url_path="close")
    def close(self, request, pk=None):
        job = close_job(self.get_object())
        return Response(JobReadSerializer(job).data)

    @action(detail=True, methods=["get"], url_path="candidates",
            permission_classes=[IsAuthenticated, IsRecruiter, IsRecruiterOfJob])
    def candidates(self, request, pk=None):
        """Return AI-ranked candidates for this job."""
        from apps.matching.services import top_candidates_for_job
        results = top_candidates_for_job(self.get_object(), limit=50)
        return Response(results)
