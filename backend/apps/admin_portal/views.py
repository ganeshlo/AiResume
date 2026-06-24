from __future__ import annotations

from django.contrib.auth import get_user_model
from rest_framework import generics, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.serializers import UserSerializer
from apps.recruiters.models import Company
from apps.recruiters.serializers import CompanySerializer
from core.permissions import IsAdmin

from .models import AuditLog, ContentModeration, PlatformSetting
from .serializers import (
    AuditLogSerializer,
    ContentModerationSerializer,
    PlatformSettingSerializer,
)

User = get_user_model()


class AdminUserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by("-created_at")
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsAdmin]
    search_fields = ("email",)


class PendingCompanyView(generics.ListAPIView):
    queryset = Company.objects.filter(is_verified=False).order_by("created_at")
    serializer_class = CompanySerializer
    permission_classes = [IsAuthenticated, IsAdmin]


class AdminCompanyListView(generics.ListAPIView):
    """All companies for the admin Companies page.  Optional ?verified=true|false."""
    serializer_class = CompanySerializer
    permission_classes = [IsAuthenticated, IsAdmin]

    def get_queryset(self):
        qs = Company.objects.all().order_by("-created_at")
        verified = self.request.query_params.get("verified")
        if verified is not None:
            qs = qs.filter(is_verified=verified.lower() == "true")
        return qs


class VerifyCompanyView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, pk):
        company = Company.objects.get(pk=pk)
        company.is_verified = True
        company.save(update_fields=["is_verified", "updated_at"])

        # Notify every recruiter linked to this company (best-effort).
        try:
            from apps.notifications.services import notify
            from apps.recruiters.models import RecruiterProfile
            for r in RecruiterProfile.objects.filter(company=company).select_related("user"):
                notify(
                    user=r.user,
                    type="company.verified",
                    title=f"{company.name} is now verified",
                    body=f"Great news! {company.name} has been verified by SmartHire admins.",
                    payload={"company_id": str(company.id)},
                )
        except Exception:  # noqa: BLE001
            import logging
            logging.getLogger(__name__).exception("verify_company_notify_failed")

        return Response(CompanySerializer(company).data)


class ModerationQueueView(generics.ListAPIView):
    queryset = ContentModeration.objects.filter(resolved=False)
    serializer_class = ContentModerationSerializer
    permission_classes = [IsAuthenticated, IsAdmin]


class AuditLogListView(generics.ListAPIView):
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, IsAdmin]
    filterset_fields = ("action", "entity_type", "actor")


class PlatformSettingsViewSet(viewsets.ModelViewSet):
    queryset = PlatformSetting.objects.all()
    serializer_class = PlatformSettingSerializer
    permission_classes = [IsAuthenticated, IsAdmin]


class AnalyticsOverviewView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        from datetime import timedelta

        from django.utils import timezone

        from apps.applications.models import Application
        from apps.jobs.models import Job

        now = timezone.now()
        last_30 = now - timedelta(days=30)

        users_total      = User.objects.count()
        students_total   = User.objects.filter(role="STUDENT").count()
        recruiters_total = User.objects.filter(role="RECRUITER").count()
        admins_total     = User.objects.filter(role="ADMIN").count()
        companies_total  = Company.objects.count()
        companies_pending = Company.objects.filter(is_verified=False).count()
        jobs_total = Job.objects.count()
        jobs_open  = Job.objects.filter(status="PUBLISHED").count()
        apps_total   = Application.objects.count()
        apps_last_30 = Application.objects.filter(applied_at__gte=last_30).count()

        from apps.analytics.selectors import daily_series

        external_total = 0
        try:
            from apps.external_jobs.models import ExternalJobPosting
            external_total = ExternalJobPosting.objects.count()
        except Exception:  # noqa: BLE001
            external_total = 0

        by_role = [
            {"role": "STUDENT",   "count": students_total},
            {"role": "RECRUITER", "count": recruiters_total},
            {"role": "ADMIN",     "count": admins_total},
        ]

        return Response({
            # canonical
            "users":         users_total,
            "students":      students_total,
            "recruiters":    recruiters_total,
            "companies":     companies_total,
            "jobs_total":    jobs_total,
            "jobs_open":     jobs_open,
            "applications":  apps_total,
            # SPA aliases (what the dashboard reads today)
            "users_total":     users_total,
            "students_total":  students_total,
            "recruiters_total": recruiters_total,
            "admins_total":    admins_total,
            "companies_total": companies_total,
            "companies_pending": companies_pending,
            "active_jobs":     jobs_open,
            "applications_30d": apps_last_30,
            # charts
            "external_postings":       external_total,
            "by_role":                 by_role,
            "applications_timeseries": daily_series(Application.objects.all(), "applied_at", days=30),
            "users_timeseries":        daily_series(User.objects.all(), "created_at", days=30),
        })
