"""Student domain models."""
from __future__ import annotations

from django.conf import settings
from django.db import models

from core.mixins import BaseModel


class Proficiency(models.TextChoices):
    BEGINNER     = "BEGINNER",     "Beginner"
    INTERMEDIATE = "INTERMEDIATE", "Intermediate"
    ADVANCED     = "ADVANCED",     "Advanced"
    EXPERT       = "EXPERT",       "Expert"


class StudentProfile(BaseModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="student_profile",
    )
    first_name       = models.CharField(max_length=100)
    last_name        = models.CharField(max_length=100)
    headline         = models.CharField(max_length=255, blank=True)
    summary          = models.TextField(blank=True)
    phone            = models.CharField(max_length=20, blank=True)
    location         = models.CharField(max_length=255, blank=True)
    linkedin_url     = models.URLField(max_length=500, blank=True)
    github_url       = models.URLField(max_length=500, blank=True)
    portfolio_url    = models.URLField(max_length=500, blank=True)
    avatar_url       = models.URLField(max_length=500, blank=True)
    avatar           = models.FileField(upload_to="avatars/", max_length=500, null=True, blank=True)
    years_experience = models.DecimalField(max_digits=4, decimal_places=1, default=0)

    skills = models.ManyToManyField("StudentSkill", related_name="students", blank=True)

    class Meta:
        db_table = "student_profiles"

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name}"


class Skill(BaseModel):
    name     = models.CharField(max_length=120, unique=True)
    category = models.CharField(max_length=100, blank=True)
    aliases  = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "skills"
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class StudentSkill(models.Model):
    """Through table for student↔skill with proficiency."""
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="student_skills")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)
    proficiency = models.CharField(max_length=15, choices=Proficiency.choices, default=Proficiency.INTERMEDIATE)
    years = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)

    class Meta:
        db_table = "student_skills"
        unique_together = ("student", "skill")


class Education(BaseModel):
    student        = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="educations")
    institution    = models.CharField(max_length=255)
    degree         = models.CharField(max_length=150)
    field_of_study = models.CharField(max_length=150, blank=True)
    grade          = models.CharField(max_length=50, blank=True)
    start_date     = models.DateField(null=True, blank=True)
    end_date       = models.DateField(null=True, blank=True)
    is_current     = models.BooleanField(default=False)
    description    = models.TextField(blank=True)

    class Meta:
        db_table = "educations"
        ordering = ("-end_date",)


class Experience(BaseModel):
    student         = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="experiences")
    company_name    = models.CharField(max_length=255)
    title           = models.CharField(max_length=150)
    employment_type = models.CharField(max_length=50, blank=True)
    location        = models.CharField(max_length=255, blank=True)
    start_date      = models.DateField()
    end_date        = models.DateField(null=True, blank=True)
    is_current      = models.BooleanField(default=False)
    description     = models.TextField(blank=True)

    class Meta:
        db_table = "experiences"
        ordering = ("-end_date",)


class Project(BaseModel):
    student     = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="projects")
    title       = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    tech_stack  = models.JSONField(default=list, blank=True)
    url         = models.URLField(max_length=500, blank=True)
    start_date  = models.DateField(null=True, blank=True)
    end_date    = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "projects"


class Certification(BaseModel):
    student        = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="certifications")
    name           = models.CharField(max_length=255)
    issuer         = models.CharField(max_length=255, blank=True)
    issued_on      = models.DateField(null=True, blank=True)
    expires_on     = models.DateField(null=True, blank=True)
    credential_url = models.URLField(max_length=500, blank=True)

    class Meta:
        db_table = "certifications"
