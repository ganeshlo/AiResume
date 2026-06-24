from django.contrib import admin

from .models import Certification, Education, Experience, Project, Skill, StudentProfile, StudentSkill


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "headline", "location", "years_experience")
    search_fields = ("first_name", "last_name", "user__email")


admin.site.register([Skill, StudentSkill, Education, Experience, Project, Certification])
