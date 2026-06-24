"""Constants & enums for the accounts module."""
from django.db import models


class UserRole(models.TextChoices):
    STUDENT = "STUDENT", "Student"
    RECRUITER = "RECRUITER", "Recruiter"
    ADMIN = "ADMIN", "Administrator"
