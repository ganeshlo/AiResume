from __future__ import annotations

from rest_framework import serializers

from .models import JobAlert, SavedJob


class SavedJobSerializer(serializers.ModelSerializer):
    job_id          = serializers.UUIDField(write_only=True, required=False)
    external_job_id = serializers.UUIDField(write_only=True, required=False)
    kind            = serializers.SerializerMethodField()
    target          = serializers.SerializerMethodField()

    class Meta:
        model = SavedJob
        fields = ("id", "kind", "target", "job_id", "external_job_id", "created_at")
        read_only_fields = ("id", "created_at")

    def get_kind(self, obj) -> str:
        return "internal" if obj.job_id else "external"

    def get_target(self, obj) -> dict:
        if obj.job_id:
            j = obj.job
            return {
                "kind":     "internal",
                "id":       str(j.id),
                "title":    j.title,
                "company":  getattr(j.company, "name", ""),
                "location": j.location,
                "link":     f"/student/jobs/{j.id}",
            }
        p = obj.external
        return {
            "kind":      "external",
            "id":        str(p.id),
            "title":     p.title,
            "company":   p.company,
            "location":  p.location,
            "source":    p.source_label,
            "apply_url": p.apply_url,
            "link":      f"/student/external-jobs/{p.id}",
        }


class JobAlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobAlert
        fields = (
            "id", "name", "keywords", "location", "employment_type",
            "experience_level", "remote_only", "sources", "is_active",
            "last_matched_at", "created_at",
        )
        read_only_fields = ("id", "last_matched_at", "created_at")
