from rest_framework import serializers

from .models import Notification, NotificationPreference
from .services import CATEGORIES, CATEGORY_KEYS


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ("id", "type", "title", "body", "payload", "read_at", "created_at")
        read_only_fields = fields


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    available_categories = serializers.SerializerMethodField()

    class Meta:
        model = NotificationPreference
        fields = (
            "email_enabled", "in_app_enabled", "push_enabled", "digest_frequency",
            "muted_categories", "available_categories",
        )

    def get_available_categories(self, _obj) -> list[dict]:
        return CATEGORIES

    def validate_muted_categories(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Expected a list of category keys.")
        unknown = [k for k in value if k not in CATEGORY_KEYS]
        if unknown:
            raise serializers.ValidationError(f"Unknown categories: {', '.join(unknown)}")
        # De-dupe while preserving order.
        return list(dict.fromkeys(value))
