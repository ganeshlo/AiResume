"""Signal handlers for accounts module."""
from __future__ import annotations

from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.accounts.models import User


@receiver(post_save, sender=User)
def create_profile_for_role(sender, instance: User, created: bool, **kwargs) -> None:
    """When a new user is created, ensure a matching profile row exists."""
    if not created:
        return

    # Lazy imports to avoid circular dependencies
    from apps.accounts.constants import UserRole

    if instance.role == UserRole.STUDENT:
        from apps.students.models import StudentProfile
        StudentProfile.objects.get_or_create(
            user=instance,
            defaults={"first_name": "", "last_name": ""},
        )
    elif instance.role == UserRole.RECRUITER:
        # Recruiter must explicitly choose company → profile created via dedicated endpoint
        pass
