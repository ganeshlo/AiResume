from django.contrib import admin

from .models import Application, ApplicationStatusHistory, InterviewSchedule


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("student", "job", "status", "score", "applied_at")
    list_filter = ("status",)
    search_fields = ("student__user__email", "job__title")


admin.site.register([ApplicationStatusHistory, InterviewSchedule])
