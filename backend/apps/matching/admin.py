from django.contrib import admin

from .models import MatchScore


@admin.register(MatchScore)
class MatchScoreAdmin(admin.ModelAdmin):
    list_display = ("student", "job", "score", "model_version", "computed_at")
    list_filter = ("model_version",)
    search_fields = ("student__user__email", "job__title")
