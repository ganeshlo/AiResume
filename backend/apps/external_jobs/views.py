"""HTTP layer for the external-jobs aggregator."""
from __future__ import annotations

from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from .models import ExternalJobPosting
from .providers import SearchQuery
from .schemas import EMPLOYMENT_TYPES, EXPERIENCE_LEVELS
from .serializers import ExternalJobPostingSerializer
from .services import aggregate


class ExternalJobsThrottle(UserRateThrottle):
    """Tight throttle to keep upstream free tiers happy."""
    scope = "external_jobs"
    rate = "30/min"


def _truthy(v: str | None) -> bool:
    return (v or "").strip().lower() in {"1", "true", "yes", "on"}


class ExternalJobSearchView(APIView):
    """GET /api/v1/external-jobs/search/?q=…&location=…&employment_type=…"""
    permission_classes = [IsAuthenticated]
    throttle_classes   = [ExternalJobsThrottle]

    def get(self, request):
        et = (request.query_params.get("employment_type") or "").upper()
        if et and et not in EMPLOYMENT_TYPES:
            et = ""
        xp = (request.query_params.get("experience_level") or "").upper()
        if xp and xp not in EXPERIENCE_LEVELS:
            xp = ""

        try:
            max_days = int(request.query_params.get("max_days_old", 15))
        except (TypeError, ValueError):
            max_days = 15
        max_days = max(1, min(max_days, 30))

        try:
            limit = int(request.query_params.get("limit", 200))
        except (TypeError, ValueError):
            limit = 200
        limit = max(10, min(limit, 1500))

        official_only = _truthy(request.query_params.get("official_only"))

        q = SearchQuery(
            q                =(request.query_params.get("q") or "").strip(),
            location         =(request.query_params.get("location") or "").strip(),
            country          =(request.query_params.get("country") or "").strip(),
            employment_type  =et,
            experience_level =xp,
            remote_only      =_truthy(request.query_params.get("remote_only")),
            max_days_old     =max_days,
            limit            =limit,
        )
        return Response(aggregate(q, official_only=official_only))


class ExternalJobsMetaView(APIView):
    """GET /api/v1/external-jobs/meta/ — enums + enabled-provider list, for the SPA."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from .providers import all_providers
        all_provs     = all_providers()
        company_provs = all_providers(official_only=True)
        return Response({
            "employment_types":  list(EMPLOYMENT_TYPES),
            "experience_levels": list(EXPERIENCE_LEVELS),
            "providers": [
                {"id": p.source, "label": p.source_label, "category": p.category}
                for p in all_provs
            ],
            "company_providers": [
                {"id": p.source, "label": p.source_label}
                for p in company_provs
            ],
        })


class ExternalJobPostingDetailView(generics.RetrieveAPIView):
    """GET /api/v1/external-jobs/postings/<uuid>/ — a persisted external posting.

    Backs notification deep-links so a student can open the job and apply even
    after the live search cache has expired.
    """
    queryset = ExternalJobPosting.objects.all()
    serializer_class = ExternalJobPostingSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "pk"
