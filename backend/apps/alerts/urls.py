from rest_framework.routers import DefaultRouter

from .views import JobAlertViewSet, SavedJobViewSet

router = DefaultRouter()
router.register(r"saved-jobs", SavedJobViewSet, basename="saved-jobs")
router.register(r"job-alerts", JobAlertViewSet, basename="job-alerts")

urlpatterns = router.urls
