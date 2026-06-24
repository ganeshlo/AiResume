from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AdminCompanyListView,
    AdminUserViewSet,
    AnalyticsOverviewView,
    AuditLogListView,
    ModerationQueueView,
    PendingCompanyView,
    PlatformSettingsViewSet,
    VerifyCompanyView,
)

app_name = "admin_portal"

router = DefaultRouter()
router.register(r"users",    AdminUserViewSet,        basename="admin-users")
router.register(r"settings", PlatformSettingsViewSet, basename="admin-settings")

urlpatterns = [
    path("",                                include(router.urls)),
    path("companies/",                      AdminCompanyListView.as_view(),  name="companies"),
    path("companies/pending/",              PendingCompanyView.as_view(),    name="pending-companies"),
    path("companies/<uuid:pk>/verify/",     VerifyCompanyView.as_view(),     name="verify-company"),
    path("moderation/queue/",               ModerationQueueView.as_view(),   name="moderation-queue"),
    path("audit-logs/",                     AuditLogListView.as_view(),      name="audit-logs"),
    path("analytics/overview/",             AnalyticsOverviewView.as_view(), name="analytics-overview"),
]
