from django.contrib import admin

from .models import ExternalJobPosting


@admin.register(ExternalJobPosting)
class ExternalJobPostingAdmin(admin.ModelAdmin):
    list_display = ("title", "company", "source", "location", "is_remote", "posted_at", "created_at")
    list_filter = ("source", "is_remote", "employment_type", "experience_level")
    search_fields = ("title", "company", "external_id")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-posted_at",)
