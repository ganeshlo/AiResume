"""Reusable DRF permission classes."""
from __future__ import annotations

from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.accounts.constants import UserRole


class IsStudent(BasePermission):
    message = "Only students can perform this action."

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated
                    and request.user.role == UserRole.STUDENT)


class IsRecruiter(BasePermission):
    message = "Only recruiters can perform this action."

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated
                    and request.user.role == UserRole.RECRUITER)


class IsAdmin(BasePermission):
    message = "Administrator privileges required."

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated
                    and request.user.role == UserRole.ADMIN)


class IsOwner(BasePermission):
    """Object must expose `.user_id` / `.user` matching request.user, OR a one-hop
    related object that does (`.student.user`, `.recruiter.user`, etc.).
    """

    def has_object_permission(self, request, view, obj) -> bool:
        # Direct ownership
        owner_id = getattr(obj, "user_id", None) or getattr(getattr(obj, "user", None), "id", None)
        if owner_id == request.user.id:
            return True
        # One-hop ownership via common related profile fields
        for attr in ("student", "recruiter", "profile"):
            rel = getattr(obj, attr, None)
            if rel is not None:
                rel_owner = getattr(rel, "user_id", None) or getattr(getattr(rel, "user", None), "id", None)
                if rel_owner == request.user.id:
                    return True
        return False


class IsOwnerOrReadOnly(IsOwner):
    def has_object_permission(self, request, view, obj) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return super().has_object_permission(request, view, obj)


class IsRecruiterOfJob(BasePermission):
    """Recruiter must belong to the company that owns the Job."""

    def has_object_permission(self, request, view, obj) -> bool:
        rp = getattr(request.user, "recruiter_profile", None)
        if rp is None:
            return False
        company_id = getattr(obj, "company_id", None) or getattr(obj.job, "company_id", None)
        return company_id == rp.company_id
