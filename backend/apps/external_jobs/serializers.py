from __future__ import annotations

from rest_framework import serializers

from .models import ExternalJobPosting


class ExternalJobPostingSerializer(serializers.ModelSerializer):
    """Read-only view of a persisted external posting (matches the live
    ``NormalizedJob`` dict shape the SPA already understands)."""

    class Meta:
        model = ExternalJobPosting
        fields = (
            "id", "external_id", "source", "source_label", "title", "company",
            "company_logo", "location", "is_remote", "country", "employment_type",
            "experience_level", "description_html", "tags", "salary_min",
            "salary_max", "salary_currency", "apply_url", "posted_at", "created_at",
        )
        read_only_fields = fields
