from rest_framework import serializers

from .models import AuditLog, ContentModeration, PlatformSetting


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = "__all__"
        # Audit logs are append-only; the AuditLog view is GET-only so
        # no extra read_only_fields config is needed.


class PlatformSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlatformSetting
        fields = "__all__"


class ContentModerationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentModeration
        fields = "__all__"
