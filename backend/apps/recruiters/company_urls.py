"""URLs for `/api/v1/companies/` — mounted separately in config/urls.py."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CompanyViewSet

router = DefaultRouter()
router.register(r"", CompanyViewSet, basename="companies")

urlpatterns = [path("", include(router.urls))]
