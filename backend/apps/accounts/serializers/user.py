"""User read serializer."""
from __future__ import annotations

from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.accounts.constants import UserRole

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Public user shape used by /auth/me/ AND the admin user list.

    `first_name` / `last_name` are sourced from the linked profile (Student
    or Recruiter) when available, so the admin page can show a real name.
    `date_joined` is an alias for the `created_at` timestamp to match the
    convention the SPA expects.
    `onboarded` tells the SPA whether to push the user through the
    role-specific onboarding wizard (currently used by recruiters who
    haven't created a company yet).
    """

    first_name = serializers.SerializerMethodField()
    last_name  = serializers.SerializerMethodField()
    date_joined = serializers.DateTimeField(source="created_at", read_only=True)
    onboarded   = serializers.SerializerMethodField()
    profile     = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id", "email", "role",
            "first_name", "last_name",
            "is_active", "is_staff", "is_verified",
            "onboarded", "profile",
            "last_login_at", "date_joined", "created_at",
        )
        # `is_active` is writable so admins can deactivate / reactivate users.
        read_only_fields = (
            "id", "email", "role", "is_staff", "is_verified",
            "first_name", "last_name", "onboarded", "profile",
            "last_login_at", "date_joined", "created_at",
        )

    def get_first_name(self, obj) -> str:
        profile = self._profile(obj)
        return getattr(profile, "first_name", "") or ""

    def get_last_name(self, obj) -> str:
        profile = self._profile(obj)
        return getattr(profile, "last_name", "") or ""

    def get_onboarded(self, obj) -> bool:
        # Students get a profile auto-created via signal at register-time, so they
        # are always onboarded.  Recruiters must complete the company wizard.
        if obj.role == UserRole.RECRUITER:
            return self._profile(obj) is not None
        return True

    def get_profile(self, obj) -> dict | None:
        profile = self._profile(obj)
        if profile is None:
            return None
        out = {"id": str(profile.id)}
        if obj.role == UserRole.RECRUITER and getattr(profile, "company_id", None):
            company = getattr(profile, "company", None)
            if company is not None:
                out["company"] = {
                    "id":   str(company.id),
                    "name": company.name,
                    "slug": company.slug,
                }
        return out

    @staticmethod
    def _profile(obj):
        if obj.role == UserRole.STUDENT:
            return getattr(obj, "student_profile", None)
        if obj.role == UserRole.RECRUITER:
            return getattr(obj, "recruiter_profile", None)
        return None
