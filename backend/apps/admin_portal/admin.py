from django.contrib import admin

from .models import AuditLog, ContentModeration, PlatformSetting


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("actor", "action", "entity_type", "entity_id", "created_at")
    list_filter = ("action", "entity_type")
    search_fields = ("actor__email", "entity_id")
    readonly_fields = ("actor", "action", "entity_type", "entity_id", "metadata",
                       "ip_address", "user_agent", "created_at")


admin.site.register([PlatformSetting, ContentModeration])
