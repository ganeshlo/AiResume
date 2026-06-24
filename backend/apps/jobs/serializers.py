from __future__ import annotations

from rest_framework import serializers

from apps.recruiters.serializers import CompanySerializer
from apps.students.models import Skill
from apps.students.serializers import SkillSerializer

from .models import Job, JobSkillRequirement


class JobSkillRequirementSerializer(serializers.ModelSerializer):
    skill = SkillSerializer(read_only=True)
    skill_id = serializers.PrimaryKeyRelatedField(
        queryset=Skill.objects.all(), source="skill", write_only=True
    )

    class Meta:
        model = JobSkillRequirement
        fields = ("skill", "skill_id", "weight", "is_required")


class JobReadSerializer(serializers.ModelSerializer):
    company = CompanySerializer(read_only=True)
    skill_requirements = JobSkillRequirementSerializer(many=True, read_only=True)
    # SPA reads `employment_type` — keep the canonical `job_type` AND alias it.
    employment_type = serializers.CharField(source="job_type", read_only=True)
    # Populated by `JobViewSet.get_queryset` with a `Count("applications")`
    # annotation — gracefully falls back to 0 for objects without it.
    applications_count = serializers.SerializerMethodField()

    class Meta:
        model = Job
        fields = (
            "id", "company", "title", "description", "responsibilities", "requirements",
            "location", "work_mode", "job_type", "employment_type",
            "experience_min", "experience_max",
            "salary_min", "salary_max", "currency",
            "status", "published_at", "closes_at",
            "skill_requirements", "applications_count",
            "created_at", "updated_at",
        )

    def get_applications_count(self, obj) -> int:
        return getattr(obj, "applications_count_annot", None) or obj.applications.count()


class JobWriteSerializer(serializers.ModelSerializer):
    skill_requirements = JobSkillRequirementSerializer(many=True, required=False)
    # Accept `employment_type` from the SPA and store it as `job_type`.
    employment_type = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = Job
        fields = (
            "title", "description", "responsibilities", "requirements",
            "location", "work_mode", "job_type", "employment_type",
            "experience_min", "experience_max",
            "salary_min", "salary_max", "currency",
            "closes_at", "skill_requirements",
        )

    def validate(self, attrs):
        if (et := attrs.pop("employment_type", None)) and not attrs.get("job_type"):
            attrs["job_type"] = et
        return attrs

    def create(self, validated_data):
        skills_data = validated_data.pop("skill_requirements", [])
        job = Job.objects.create(**validated_data)
        for sd in skills_data:
            JobSkillRequirement.objects.create(job=job, **sd)
        return job
