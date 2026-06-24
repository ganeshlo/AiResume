from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.text import slugify

from core.mixins import BaseModel


class Company(BaseModel):
    name         = models.CharField(max_length=255)
    slug         = models.SlugField(max_length=255, unique=True)
    website      = models.URLField(max_length=500, blank=True)
    industry     = models.CharField(max_length=100, blank=True)
    size         = models.CharField(max_length=50, blank=True)
    headquarters = models.CharField(max_length=255, blank=True)
    description  = models.TextField(blank=True)
    logo_url     = models.URLField(max_length=500, blank=True)
    is_verified  = models.BooleanField(default=False)

    class Meta:
        db_table = "companies"
        ordering = ("name",)

    def save(self, *args, **kwargs) -> None:
        if not self.slug:
            base = slugify(self.name) or "company"
            slug = base
            n = 2
            # Disambiguate against any existing rows (different PK).
            while Company.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{n}"
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class RecruiterProfile(BaseModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="recruiter_profile",
    )
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="recruiters")
    first_name  = models.CharField(max_length=100)
    last_name   = models.CharField(max_length=100)
    designation = models.CharField(max_length=150, blank=True)
    phone       = models.CharField(max_length=20, blank=True)
    avatar_url  = models.URLField(max_length=500, blank=True)
    is_company_admin = models.BooleanField(default=False)

    class Meta:
        db_table = "recruiter_profiles"

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name} @ {self.company.name}"
