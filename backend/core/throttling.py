"""Throttle classes for different endpoint scopes."""
from __future__ import annotations

from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle, UserRateThrottle


class BurstAnonThrottle(AnonRateThrottle):
    scope = "anon"


class SustainedUserThrottle(UserRateThrottle):
    scope = "user"


class LoginThrottle(ScopedRateThrottle):
    scope = "login"


class AIEngineThrottle(ScopedRateThrottle):
    scope = "ai_engine"


class AIChatThrottle(ScopedRateThrottle):
    scope = "ai_chat"


class ResumeUploadThrottle(ScopedRateThrottle):
    scope = "resume_upload"
