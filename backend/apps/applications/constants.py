"""Application status FSM."""
from django.db import models


class ApplicationStatus(models.TextChoices):
    APPLIED     = "APPLIED",     "Applied"
    SCREENING   = "SCREENING",   "Screening"
    SHORTLISTED = "SHORTLISTED", "Shortlisted"
    INTERVIEW   = "INTERVIEW",   "Interview"
    OFFER       = "OFFER",       "Offer"
    HIRED       = "HIRED",       "Hired"
    REJECTED    = "REJECTED",    "Rejected"
    WITHDRAWN   = "WITHDRAWN",   "Withdrawn"


# Valid transitions for the FSM
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    ApplicationStatus.APPLIED:     {ApplicationStatus.SCREENING, ApplicationStatus.REJECTED, ApplicationStatus.WITHDRAWN},
    ApplicationStatus.SCREENING:   {ApplicationStatus.SHORTLISTED, ApplicationStatus.REJECTED, ApplicationStatus.WITHDRAWN},
    ApplicationStatus.SHORTLISTED: {ApplicationStatus.INTERVIEW, ApplicationStatus.REJECTED, ApplicationStatus.WITHDRAWN},
    ApplicationStatus.INTERVIEW:   {ApplicationStatus.OFFER, ApplicationStatus.REJECTED, ApplicationStatus.WITHDRAWN},
    ApplicationStatus.OFFER:       {ApplicationStatus.HIRED, ApplicationStatus.REJECTED, ApplicationStatus.WITHDRAWN},
    ApplicationStatus.HIRED:       set(),
    ApplicationStatus.REJECTED:    set(),
    ApplicationStatus.WITHDRAWN:   set(),
}
