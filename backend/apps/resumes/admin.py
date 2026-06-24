from django.contrib import admin

from .models import ParsedResume, Resume, ResumeEmbedding


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ("student", "file_name", "version", "is_primary", "status", "created_at")
    list_filter = ("status", "is_primary")
    search_fields = ("student__user__email", "file_name")


admin.site.register([ParsedResume, ResumeEmbedding])
