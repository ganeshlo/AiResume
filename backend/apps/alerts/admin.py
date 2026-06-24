from django.contrib import admin

from .models import JobAlert, SavedJob


@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):
    list_display = ("student", "job", "external", "created_at")
    search_fields = ("student__user__email", "job__title", "external__title")


@admin.register(JobAlert)
class JobAlertAdmin(admin.ModelAdmin):
    list_display = ("student", "name", "keywords", "location", "sources", "is_active", "last_matched_at")
    list_filter = ("is_active", "sources", "remote_only")
    search_fields = ("student__user__email", "name", "keywords")
