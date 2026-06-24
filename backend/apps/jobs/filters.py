from __future__ import annotations

from django_filters import rest_framework as filters

from .models import Job


class JobFilter(filters.FilterSet):
    company = filters.CharFilter(field_name="company__slug")
    location = filters.CharFilter(lookup_expr="icontains")
    skill = filters.CharFilter(field_name="skill_requirements__skill__name", lookup_expr="iexact")
    min_salary = filters.NumberFilter(field_name="salary_min", lookup_expr="gte")
    max_salary = filters.NumberFilter(field_name="salary_max", lookup_expr="lte")

    class Meta:
        model = Job
        fields = ("status", "work_mode", "job_type", "location", "company")
