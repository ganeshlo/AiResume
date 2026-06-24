"""Student-domain serializers (nested for profile read, flat for write)."""
from __future__ import annotations

from django.conf import settings
from rest_framework import serializers

from .models import (
    Certification,
    Education,
    Experience,
    Project,
    Proficiency,
    Skill,
    StudentProfile,
    StudentSkill,
)


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ("id", "name", "category")


class StudentSkillSerializer(serializers.ModelSerializer):
    skill = SkillSerializer(read_only=True)
    skill_id = serializers.PrimaryKeyRelatedField(
        queryset=Skill.objects.all(), source="skill", write_only=True
    )

    class Meta:
        model = StudentSkill
        fields = ("id", "skill", "skill_id", "proficiency", "years")


class StudentSkillWriteSerializer(serializers.ModelSerializer):
    """Add / edit a skill by name (the Skill row is created on demand)."""
    skill = SkillSerializer(read_only=True)
    name = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = StudentSkill
        fields = ("id", "skill", "name", "proficiency", "years")

    def create(self, validated_data):
        name = (validated_data.pop("name", "") or "").strip()
        if not name:
            raise serializers.ValidationError({"name": "Skill name is required."})
        skill = (Skill.objects.filter(name__iexact=name).first()
                 or Skill.objects.create(name=name))
        student = validated_data["student"]
        # Dedupe on (student, skill): editing an existing skill updates it.
        obj, _ = StudentSkill.objects.update_or_create(
            student=student, skill=skill,
            defaults={
                "proficiency": validated_data.get("proficiency", Proficiency.INTERMEDIATE),
                "years": validated_data.get("years"),
            },
        )
        return obj

    def update(self, instance, validated_data):
        validated_data.pop("name", None)   # renaming a skill is add-new, not edit
        return super().update(instance, validated_data)


class EducationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Education
        fields = "__all__"
        read_only_fields = ("id", "student", "created_at", "updated_at")


class ExperienceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Experience
        fields = "__all__"
        read_only_fields = ("id", "student", "created_at", "updated_at")


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = "__all__"
        read_only_fields = ("id", "student", "created_at", "updated_at")


class CertificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Certification
        fields = "__all__"
        read_only_fields = ("id", "student", "created_at", "updated_at")


class StudentProfileSerializer(serializers.ModelSerializer):
    educations     = EducationSerializer(many=True, read_only=True)
    experiences    = ExperienceSerializer(many=True, read_only=True)
    projects       = ProjectSerializer(many=True, read_only=True)
    certifications = CertificationSerializer(many=True, read_only=True)
    skills         = StudentSkillSerializer(source="student_skills", many=True, read_only=True)

    # `bio` is an alias for `summary` so the SPA's profile form can keep using
    # `bio`. Both names are accepted on PATCH.
    bio       = serializers.CharField(source="summary", required=False, allow_blank=True)
    full_name = serializers.SerializerMethodField()
    email     = serializers.EmailField(source="user.email", read_only=True)
    completeness = serializers.SerializerMethodField()
    photo_url = serializers.SerializerMethodField()

    class Meta:
        model = StudentProfile
        fields = (
            "id", "email", "first_name", "last_name", "full_name",
            "headline", "summary", "bio",
            "phone", "location", "linkedin_url", "github_url",
            "portfolio_url", "avatar_url", "photo_url", "years_experience",
            "educations", "experiences", "projects", "certifications", "skills",
            "completeness",
            "created_at", "updated_at",
        )
        read_only_fields = ("id", "email", "full_name", "completeness", "photo_url",
                            "created_at", "updated_at")

    def get_full_name(self, obj) -> str:
        return f"{obj.first_name} {obj.last_name}".strip() or obj.user.email

    def get_photo_url(self, obj) -> str:
        """Uploaded avatar or external avatar URL fallback.

        In dev the path stays root-relative so the Vite ``/media`` proxy
        resolves it. In production (DEBUG off) it is upgraded to an absolute
        URL so the SPA can load it from a different host than the API."""
        if obj.avatar:
            url = obj.avatar.url
            if url.startswith(("http://", "https://")):
                return url
            if not url.startswith("/"):
                url = "/" + url
            request = self.context.get("request")
            if request is not None and not settings.DEBUG:
                return request.build_absolute_uri(url)
            return url
        return obj.avatar_url or ""

    def get_completeness(self, obj) -> int:
        """A 0–100 profile-strength score across key sections."""
        checks = [
            bool(obj.first_name and obj.last_name),
            bool(obj.headline),
            bool(obj.summary),
            bool(obj.location),
            float(obj.years_experience or 0) > 0,
            bool(obj.linkedin_url or obj.github_url or obj.portfolio_url),
            bool(obj.avatar_url or obj.avatar),
            len(obj.experiences.all()) > 0,
            len(obj.educations.all()) > 0,
            len(obj.student_skills.all()) > 0,
            len(obj.projects.all()) > 0,
            len(obj.certifications.all()) > 0,
        ]
        return round(100 * sum(checks) / len(checks))
