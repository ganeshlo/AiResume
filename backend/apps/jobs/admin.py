from django.contrib import admin

from .models import Job, JobEmbedding, JobSkillRequirement


class JobSkillInline(admin.TabularInline):
    model = JobSkillRequirement
    extra = 0


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ("title", "company", "status", "work_mode", "job_type", "published_at")
    list_filter = ("status", "work_mode", "job_type")
    search_fields = ("title", "company__name", "location")
    inlines = [JobSkillInline]


admin.site.register(JobEmbedding)
