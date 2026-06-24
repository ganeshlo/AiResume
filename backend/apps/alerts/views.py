from __future__ import annotations

from rest_framework import status, viewsets
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.permissions import IsStudent

from .models import JobAlert, SavedJob
from .serializers import JobAlertSerializer, SavedJobSerializer
from .services import save_job


def _student_or_404(request):
    sp = getattr(request.user, "student_profile", None)
    if sp is None:
        raise NotFound("Student profile not initialised.")
    return sp


class SavedJobViewSet(viewsets.ModelViewSet):
    """List / create / delete a student's bookmarks.

    Create with ``{"job_id": ...}`` or ``{"external_job_id": ...}``.
    Filter the list with the same query params to check a single item's state.
    """
    serializer_class = SavedJobSerializer
    permission_classes = [IsAuthenticated, IsStudent]
    http_method_names = ["get", "post", "delete", "head", "options"]

    def get_queryset(self):
        sp = getattr(self.request.user, "student_profile", None)
        if sp is None:
            return SavedJob.objects.none()
        qs = (SavedJob.objects.filter(student=sp)
              .select_related("job", "job__company", "external"))
        job_id = self.request.query_params.get("job_id")
        ext_id = self.request.query_params.get("external_job_id")
        if job_id:
            qs = qs.filter(job_id=job_id)
        if ext_id:
            qs = qs.filter(external_id=ext_id)
        return qs

    def create(self, request, *args, **kwargs):
        sp = _student_or_404(request)
        try:
            obj = save_job(
                student=sp,
                job_id=request.data.get("job_id") or None,
                external_id=request.data.get("external_job_id") or None,
            )
        except ValueError as exc:
            raise ValidationError({"detail": str(exc)}) from exc
        return Response(SavedJobSerializer(obj).data, status=status.HTTP_201_CREATED)


class JobAlertViewSet(viewsets.ModelViewSet):
    """Full CRUD for a student's saved-search alerts."""
    serializer_class = JobAlertSerializer
    permission_classes = [IsAuthenticated, IsStudent]

    def get_queryset(self):
        sp = getattr(self.request.user, "student_profile", None)
        return JobAlert.objects.filter(student=sp) if sp else JobAlert.objects.none()

    def perform_create(self, serializer):
        serializer.save(student=_student_or_404(self.request))
