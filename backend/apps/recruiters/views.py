from __future__ import annotations

from rest_framework import generics, status, viewsets
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsRecruiter

from .models import Company, RecruiterProfile
from .serializers import (
    CompanySerializer,
    RecruiterOnboardingSerializer,
    RecruiterProfileSerializer,
)
from .services import create_company_and_link_recruiter


class CompanyViewSet(viewsets.ModelViewSet):
    queryset = Company.objects.all()
    serializer_class = CompanySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field = "slug"

    def get_queryset(self):
        qs = super().get_queryset()
        if self.action == "list" and not self.request.user.is_authenticated:
            qs = qs.filter(is_verified=True)
        return qs


class MyRecruiterProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = RecruiterProfileSerializer
    permission_classes = [IsAuthenticated, IsRecruiter]

    def get_object(self) -> RecruiterProfile:
        try:
            return RecruiterProfile.objects.select_related("company").get(
                user=self.request.user
            )
        except RecruiterProfile.DoesNotExist as exc:
            # Frontend reads this to push the recruiter to the onboarding screen.
            raise NotFound({
                "code": "RECRUITER_NOT_ONBOARDED",
                "message": "Recruiter profile not set up yet. Please complete onboarding.",
            }) from exc


class RecruiterOnboardingView(APIView):
    """
    POST /api/v1/recruiters/onboarding/
    Body: see RecruiterOnboardingSerializer.

    Idempotent guard — if the recruiter already has a profile, return 409 so
    the SPA can route to the dashboard.
    """
    permission_classes = [IsAuthenticated, IsRecruiter]

    def post(self, request):
        if RecruiterProfile.objects.filter(user=request.user).exists():
            return Response(
                {"detail": "Recruiter profile already exists."},
                status=status.HTTP_409_CONFLICT,
            )
        serializer = RecruiterOnboardingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        recruiter_fields = {
            "first_name":  data["first_name"],
            "last_name":   data["last_name"],
            "designation": data.get("designation", ""),
            "phone":       data.get("phone", ""),
        }
        company_fields = {
            "website":      data.get("company_website", ""),
            "industry":     data.get("company_industry", ""),
            "size":         data.get("company_size", ""),
            "headquarters": data.get("company_headquarters", ""),
            "description":  data.get("company_description", ""),
        }
        _company, rp = create_company_and_link_recruiter(
            user=request.user,
            name=data["company_name"],
            recruiter_fields=recruiter_fields,
            **company_fields,
        )
        return Response(
            RecruiterProfileSerializer(rp).data,
            status=status.HTTP_201_CREATED,
        )
