from __future__ import annotations

from django.http import QueryDict
from rest_framework import serializers

from core.validators import (
    resume_extension_validator,
    validate_resume_magic_bytes,
    validate_resume_size,
)

from .models import ParsedResume, Resume, ResumeStatus, ResumeTemplate


class ResumeUploadSerializer(serializers.ModelSerializer):
    """Accepts a multipart upload.  Accepts both `is_primary` (canonical) and
    `is_default` (SPA alias) for the 'mark as default resume' flag.

    NOTE: We deliberately do NOT declare `is_default` as a BooleanField with
    `source="is_primary"`. DRF's BooleanField.get_value() returns ``False`` for
    *missing* keys when the input is HTML/form-data — which would silently
    clobber an explicit ``is_primary=true`` payload. Instead we coalesce both
    keys in ``validate()`` by reading the *raw* input."""
    file = serializers.FileField(
        validators=[resume_extension_validator, validate_resume_size, validate_resume_magic_bytes],
    )

    class Meta:
        model = Resume
        fields = ("id", "file", "is_primary", "status", "created_at")
        read_only_fields = ("id", "status", "created_at")
        extra_kwargs = {"is_primary": {"required": False, "default": False}}

    # ---- alias support without the BooleanField-overwrite bug ----
    _TRUTHY = {"true", "1", "yes", "on", "t", "y"}

    @classmethod
    def _to_bool(cls, value) -> bool:
        if isinstance(value, bool):
            return value
        if value is None:
            return False
        return str(value).strip().lower() in cls._TRUTHY

    def to_internal_value(self, data):
        # Coalesce SPA alias *before* DRF field validation runs.
        if hasattr(data, "getlist"):  # QueryDict / multipart
            if "is_default" in data and "is_primary" not in data:
                # Mutate a shallow copy — QueryDicts are immutable by default.
                if isinstance(data, QueryDict):
                    data = data.copy()
                data["is_primary"] = data.get("is_default")
        elif isinstance(data, dict):
            if "is_default" in data and "is_primary" not in data:
                data = {**data, "is_primary": data["is_default"]}
        return super().to_internal_value(data)

    def create(self, validated_data):
        file = validated_data["file"]
        validated_data.update(
            file_name=file.name,
            mime_type=file.content_type,
            size_bytes=file.size,
            status=ResumeStatus.UPLOADED,
        )
        return super().create(validated_data)


class ResumeSerializer(serializers.ModelSerializer):
    """Read shape — adds SPA aliases `original_filename`, `is_default`,
    plus a `download_url` resolved from the storage backend."""
    original_filename = serializers.CharField(source="file_name", read_only=True)
    is_default       = serializers.BooleanField(source="is_primary", read_only=True)
    download_url     = serializers.SerializerMethodField()

    class Meta:
        model = Resume
        fields = ("id",
                  "file_name", "original_filename",
                  "mime_type", "size_bytes", "version",
                  "is_primary", "is_default",
                  "source", "template", "content",
                  "status", "download_url", "created_at", "updated_at")
        read_only_fields = fields

    def get_download_url(self, obj) -> str | None:
        try:
            return obj.file.url if obj.file else None
        except Exception:  # noqa: BLE001
            return None


class BuiltResumeWriteSerializer(serializers.ModelSerializer):
    """Writes to BUILT resumes — create / update structured content + template."""
    template = serializers.ChoiceField(
        choices=ResumeTemplate.choices, required=False,
        default=ResumeTemplate.CLASSIC,
    )
    content    = serializers.JSONField(required=False)
    is_primary = serializers.BooleanField(required=False, default=False)
    is_default = serializers.BooleanField(required=False, write_only=True)

    class Meta:
        model = Resume
        fields = ("id", "template", "content", "is_primary", "is_default",
                  "source", "status", "created_at", "updated_at")
        read_only_fields = ("id", "source", "status", "created_at", "updated_at")

    def to_internal_value(self, data):
        if isinstance(data, dict) and "is_default" in data and "is_primary" not in data:
            data = {**data, "is_primary": data["is_default"]}
        attrs = super().to_internal_value(data)
        attrs.pop("is_default", None)
        return attrs


class ParsedResumeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ParsedResume
        fields = ("id", "sections", "extracted_skills", "parsed_at")
        read_only_fields = fields
