from django.contrib import admin

from .models import Company, RecruiterProfile


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "industry", "size", "is_verified")
    list_filter = ("is_verified", "industry")
    search_fields = ("name", "headquarters")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(RecruiterProfile)
class RecruiterProfileAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "company", "is_company_admin")
    search_fields = ("first_name", "last_name", "user__email", "company__name")
