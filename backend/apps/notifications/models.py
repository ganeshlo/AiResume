from __future__ import annotations

from django.conf import settings
from django.db import models

from core.mixins import BaseModel


class Notification(BaseModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    type    = models.CharField(max_length=100, db_index=True)
    title   = models.CharField(max_length=255)
    body    = models.TextField(blank=True)
    payload = models.JSONField(default=dict, blank=True)
    read_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        db_table = "notifications"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=["user", "-created_at"],
                         condition=models.Q(read_at__isnull=True),
                         name="idx_notifications_unread"),
        ]


class NotificationPreference(BaseModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name="notification_preference")
    email_enabled    = models.BooleanField(default=True)
    in_app_enabled   = models.BooleanField(default=True)
    push_enabled     = models.BooleanField(default=False)
    digest_frequency = models.CharField(max_length=20, default="immediate")
    # Category keys the user has opted out of (applies to in-app *and* email).
    muted_categories = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "notification_preferences"
