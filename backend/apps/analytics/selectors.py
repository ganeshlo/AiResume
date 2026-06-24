from __future__ import annotations

from datetime import timedelta

from django.db.models import Avg, Count
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.applications.constants import ApplicationStatus
from apps.applications.models import Application, ApplicationStatusHistory
from apps.jobs.models import Job


def daily_series(qs, field: str, *, days: int = 30) -> list[dict]:
    """Return ``[{date, count}]`` for the last ``days`` (inclusive), gaps filled with 0."""
    now = timezone.now()
    start = (now - timedelta(days=days - 1)).date()
    rows = (
        qs.filter(**{f"{field}__date__gte": start})
        .annotate(_d=TruncDate(field))
        .values("_d")
        .annotate(_c=Count("id"))
    )
    counts = {r["_d"].isoformat(): r["_c"] for r in rows if r["_d"]}
    out = []
    for i in range(days):
        d = (start + timedelta(days=i)).isoformat()
        out.append({"date": d, "count": counts.get(d, 0)})
    return out


def _to_float(v):
    return float(v) if v is not None else None


def student_dashboard(student) -> dict:
    now = timezone.now()
    apps_qs = Application.objects.filter(student=student)
    last_30 = apps_qs.filter(applied_at__gte=now - timedelta(days=30))
    return {
        # canonical keys
        "applications_30d": last_30.count(),
        "by_status":        list(apps_qs.values("status").annotate(count=Count("id"))),
        "avg_score":        _to_float(apps_qs.aggregate(v=Avg("score"))["v"]),
        "timeseries":       daily_series(apps_qs, "applied_at", days=30),
        # SPA aliases
        "total_applications": apps_qs.count(),
        "interviews":       apps_qs.filter(status__in=("INTERVIEW",)).count(),
        "offers":           apps_qs.filter(status__in=("OFFER", "HIRED")).count(),
    }


def recruiter_dashboard(company) -> dict:
    now = timezone.now()
    jobs_qs = Job.objects.filter(company=company)
    apps_qs = Application.objects.filter(job__company=company)
    last_30 = apps_qs.filter(applied_at__gte=now - timedelta(days=30))

    # Pipeline funnel — how many applications *reached* each stage (from FSM history).
    hist = ApplicationStatusHistory.objects.filter(application__job__company=company)

    def _reached(stage) -> int:
        return hist.filter(to_status=stage).values("application").distinct().count()

    funnel = [
        {"stage": "Applied",     "count": apps_qs.count()},
        {"stage": "Screening",   "count": _reached(ApplicationStatus.SCREENING)},
        {"stage": "Shortlisted", "count": _reached(ApplicationStatus.SHORTLISTED)},
        {"stage": "Interview",   "count": _reached(ApplicationStatus.INTERVIEW)},
        {"stage": "Offer",       "count": _reached(ApplicationStatus.OFFER)},
        {"stage": "Hired",       "count": _reached(ApplicationStatus.HIRED)},
    ]

    top_jobs = [
        {
            "id": str(j["id"]),
            "title": j["title"],
            "applicants": j["applicants"],
            "avg_score": _to_float(j["avg"]),
        }
        for j in (
            jobs_qs.annotate(applicants=Count("applications"), avg=Avg("applications__score"))
            .order_by("-applicants")
            .values("id", "title", "applicants", "avg")[:5]
        )
    ]

    return {
        # canonical keys
        "open_jobs":         jobs_qs.filter(status="PUBLISHED").count(),
        "total_applicants":  apps_qs.count(),
        "shortlisted":       apps_qs.filter(status="SHORTLISTED").count(),
        "hired":             apps_qs.filter(status="HIRED").count(),
        "applications_by_status": list(apps_qs.values("status").annotate(count=Count("id"))),
        "avg_match_score":   _to_float(apps_qs.aggregate(v=Avg("score"))["v"]),
        "timeseries":        daily_series(apps_qs, "applied_at", days=30),
        "funnel":            funnel,
        "top_jobs":          top_jobs,
        # SPA aliases
        "active_jobs":       jobs_qs.filter(status="PUBLISHED").count(),
        "total_jobs":        jobs_qs.count(),
        "in_review":         apps_qs.filter(status__in=("APPLIED", "SCREENING")).count(),
        "hired_30d":         last_30.filter(status="HIRED").count(),
        "applications_30d":  last_30.count(),
    }
