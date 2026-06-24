from __future__ import annotations

from django.db import transaction

from .models import Company, RecruiterProfile


@transaction.atomic
def create_company_and_link_recruiter(
    *, user, name: str, recruiter_fields: dict | None = None, **company_fields
) -> tuple[Company, RecruiterProfile]:
    """
    Create a Company and link it to `user` via a freshly-minted RecruiterProfile.
    `recruiter_fields` is the kwargs dict for RecruiterProfile (first_name,
    last_name, designation, phone, avatar_url).  Anything left in `company_fields`
    goes to Company.
    """
    recruiter_fields = recruiter_fields or {}
    company = Company.objects.create(name=name, **company_fields)
    rp = RecruiterProfile.objects.create(
        user=user, company=company,
        first_name=recruiter_fields.get("first_name", ""),
        last_name=recruiter_fields.get("last_name", ""),
        designation=recruiter_fields.get("designation", ""),
        phone=recruiter_fields.get("phone", ""),
        avatar_url=recruiter_fields.get("avatar_url", ""),
        is_company_admin=True,
    )
    return company, rp
