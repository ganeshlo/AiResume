"""
Application services for the accounts module.
Business rules live here — NOT in views.
"""
from __future__ import annotations

import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import EmailVerificationToken

User = get_user_model()


@transaction.atomic
def register_user(
    *,
    email: str,
    password: str,
    role: str,
    first_name: str = "",
    last_name: str = "",
) -> "User":
    """Create a new user, populate the role-specific profile, and issue
    an email-verification token. Profile creation is handled by the
    `post_save` signal on `User` — we just patch the names afterwards
    so the student gets the values they typed into the form.
    """
    user = User.objects.create_user(email=email, password=password, role=role)

    # The post_save signal already created the matching profile (for
    # students). Update the names if the student supplied them.
    _backfill_profile_names(user, first_name=first_name, last_name=last_name)

    _issue_verification_token(user)
    return user


def _backfill_profile_names(user: "User", *, first_name: str, last_name: str) -> None:
    from apps.accounts.constants import UserRole

    if user.role != UserRole.STUDENT:
        return
    if not (first_name or last_name):
        return
    profile = getattr(user, "student_profile", None)
    if profile is None:
        return
    profile.first_name = first_name or profile.first_name
    profile.last_name = last_name or profile.last_name
    profile.save(update_fields=["first_name", "last_name", "updated_at"])


def issue_tokens_for(user: "User") -> dict[str, str]:
    """Return a fresh `{access, refresh}` pair for the given user.

    Mirrors the claims injected by `TokenObtainPairSerializer.get_token`
    so the SPA gets the same shape from /register and /login.
    """
    refresh = RefreshToken.for_user(user)
    refresh["role"] = user.role
    refresh["email"] = user.email
    return {
        "refresh": str(refresh),
        "access":  str(refresh.access_token),
    }


def _issue_verification_token(user: "User") -> EmailVerificationToken:
    token = EmailVerificationToken.objects.create(
        user=user,
        token=secrets.token_urlsafe(48),
        expires_at=timezone.now() + timedelta(days=2),
    )
    # TODO: dispatch celery task → send verification email
    return token


def verify_email(*, raw_token: str) -> "User":
    token = EmailVerificationToken.objects.select_related("user").get(token=raw_token, used_at__isnull=True)
    if token.expires_at < timezone.now():
        raise ValueError("Token expired.")
    token.used_at = timezone.now()
    token.save(update_fields=["used_at"])
    user = token.user
    user.is_verified = True
    user.save(update_fields=["is_verified"])
    return user
