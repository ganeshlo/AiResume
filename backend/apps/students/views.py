"""Student-facing views."""
from __future__ import annotations

from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.permissions import IsStudent

from .models import Certification, Education, Experience, Project, StudentProfile, StudentSkill
from .serializers import (
    CertificationSerializer,
    EducationSerializer,
    ExperienceSerializer,
    ProjectSerializer,
    StudentProfileSerializer,
    StudentSkillWriteSerializer,
)
from .services import compute_dashboard, update_profile


class MyProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = StudentProfileSerializer
    permission_classes = [IsAuthenticated, IsStudent]

    def get_object(self) -> StudentProfile:
        return (
            StudentProfile.objects
            .select_related("user")
            .prefetch_related("educations", "experiences", "projects",
                              "certifications", "student_skills__skill")
            .get(user=self.request.user)
        )

    def perform_update(self, serializer):
        # Strip nested writable surrogate fields and keep only model fields
        # that `update_profile` can safely setattr.
        writable_keys = {
            "first_name", "last_name", "headline", "summary",
            "phone", "location", "linkedin_url", "github_url",
            "portfolio_url", "avatar_url", "years_experience",
        }
        clean = {k: v for k, v in serializer.validated_data.items() if k in writable_keys}
        update_profile(profile=self.get_object(), **clean)


class AvatarUploadView(generics.GenericAPIView):
    """Upload (POST) or remove (DELETE) the student's profile photo."""
    permission_classes = [IsAuthenticated, IsStudent]
    parser_classes = [MultiPartParser, FormParser]
    serializer_class = StudentProfileSerializer

    ALLOWED = {"image/jpeg", "image/png", "image/webp", "image/gif"}
    MAX_BYTES = 5 * 1024 * 1024  # 5 MB

    def _profile(self) -> StudentProfile:
        return StudentProfile.objects.select_related("user").get(user=self.request.user)

    def post(self, request):
        file = request.FILES.get("avatar")
        if not file:
            return Response({"detail": "No image file provided (field: avatar)."},
                            status=status.HTTP_400_BAD_REQUEST)
        if getattr(file, "content_type", None) not in self.ALLOWED:
            return Response({"detail": "Unsupported image type. Use JPG, PNG, WEBP, or GIF."},
                            status=status.HTTP_400_BAD_REQUEST)
        if file.size > self.MAX_BYTES:
            return Response({"detail": "Image too large (max 5 MB)."},
                            status=status.HTTP_400_BAD_REQUEST)

        profile = self._profile()
        if profile.avatar:
            profile.avatar.delete(save=False)   # replace cleanly
        profile.avatar.save(file.name, file, save=True)
        return Response(self.get_serializer(profile).data, status=status.HTTP_200_OK)

    def delete(self, request):
        profile = self._profile()
        if profile.avatar:
            profile.avatar.delete(save=True)
        return Response(self.get_serializer(profile).data, status=status.HTTP_200_OK)


class MyDashboardView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get(self, request):
        return Response(compute_dashboard(request.user.student_profile))


class _ChildOfStudentMixin(viewsets.ModelViewSet):
    """Generic mixin: all CRUD operations are scoped to the current student."""
    permission_classes = [IsAuthenticated, IsStudent]

    def get_queryset(self):
        return self.queryset.filter(student__user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(student=self.request.user.student_profile)


class EducationViewSet(_ChildOfStudentMixin):
    queryset = Education.objects.all()
    serializer_class = EducationSerializer


class ExperienceViewSet(_ChildOfStudentMixin):
    queryset = Experience.objects.all()
    serializer_class = ExperienceSerializer


class ProjectViewSet(_ChildOfStudentMixin):
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer


class CertificationViewSet(_ChildOfStudentMixin):
    queryset = Certification.objects.all()
    serializer_class = CertificationSerializer


class SkillViewSet(_ChildOfStudentMixin):
    queryset = StudentSkill.objects.select_related("skill").all()
    serializer_class = StudentSkillWriteSerializer


class RecommendationsView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get(self, request):
        # Returns a bare list so `res.data` IS the array — matches the
        # SPA's `res.data.results || res.data` pattern.
        from apps.matching.services import top_jobs_for_student
        jobs = top_jobs_for_student(request.user.student_profile, limit=20)
        return Response(jobs)
