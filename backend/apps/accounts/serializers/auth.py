"""Auth-related serializers."""
from __future__ import annotations

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer as _TokenObtainPairSerializer,
)

from apps.accounts.constants import UserRole

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    """Validates the registration payload coming from the SPA.

    The view layer never calls `.save()` on this serializer — it forwards
    `validated_data` to `services.register_user(...)` which owns the
    business rules.
    """

    email            = serializers.EmailField()
    password         = serializers.CharField(write_only=True, min_length=12, style={"input_type": "password"})
    confirm_password = serializers.CharField(write_only=True, min_length=12, style={"input_type": "password"})
    role             = serializers.ChoiceField(choices=[UserRole.STUDENT, UserRole.RECRUITER])
    first_name       = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    last_name        = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")

    def validate_email(self, value: str) -> str:
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs.pop("confirm_password"):
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        # Run Django's built-in password validators (length, common, numeric, similarity).
        validate_password(attrs["password"])
        return attrs


class TokenObtainPairSerializer(_TokenObtainPairSerializer):
    """Inject custom claims (role, email) into the JWT."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        token["email"] = user.email
        return token


class PasswordChangeSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=12)


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    token = serializers.CharField()
    new_password = serializers.CharField(min_length=12)
