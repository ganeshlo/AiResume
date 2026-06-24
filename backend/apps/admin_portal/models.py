from __future__ import annotations

from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    id          = models.BigAutoField(primary_key=True)
    actor       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    action      = models.CharField(max_length=100, db_index=True)
    entity_type = models.CharField(max_length=100, db_index=True)
    entity_id   = models.UUIDField(null=True, blank=True, db_index=True)
    metadata    = models.JSONField(default=dict, blank=True)
    ip_address  = models.GenericIPAddressField(null=True, blank=True)
    user_agent  = models.TextField(blank=True)
    created_at  = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "audit_logs"
        ordering = ("-created_at",)


class PlatformSetting(models.Model):
    key   = models.CharField(max_length=100, primary_key=True)
    value = models.JSONField()
    description = models.TextField(blank=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "platform_settings"


class ContentModeration(models.Model):
    id          = models.BigAutoField(primary_key=True)
    entity_type = models.CharField(max_length=100)
    entity_id   = models.UUIDField()
    reason      = models.CharField(max_length=255)
    reported_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name="moderation_reports")
    resolved    = models.BooleanField(default=False)
    resolution_note = models.TextField(blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "content_moderation"
        ordering = ("-created_at",)
