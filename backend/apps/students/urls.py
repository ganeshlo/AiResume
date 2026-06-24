from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    CertificationViewSet,
    EducationViewSet,
    ExperienceViewSet,
    MyDashboardView,
    MyProfileView,
    AvatarUploadView,
    ProjectViewSet,
    RecommendationsView,
    SkillViewSet,
)

app_name = "students"

router = DefaultRouter()
router.register(r"me/educations",     EducationViewSet,     basename="me-educations")
router.register(r"me/experiences",    ExperienceViewSet,    basename="me-experiences")
router.register(r"me/projects",       ProjectViewSet,       basename="me-projects")
router.register(r"me/certifications", CertificationViewSet, basename="me-certifications")
router.register(r"me/skills",         SkillViewSet,         basename="me-skills")

urlpatterns = [
    path("me/",                 MyProfileView.as_view(),     name="me"),
    path("me/avatar/",          AvatarUploadView.as_view(),  name="me-avatar"),
    path("me/dashboard/",       MyDashboardView.as_view(),   name="me-dashboard"),
    path("me/recommendations/", RecommendationsView.as_view(), name="me-recommendations"),
    path("", include(router.urls)),
]
