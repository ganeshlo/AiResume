from django.urls import path

from .views import (
    ExternalJobPostingDetailView,
    ExternalJobSearchView,
    ExternalJobsMetaView,
)

urlpatterns = [
    path("search/", ExternalJobSearchView.as_view(), name="external-jobs-search"),
    path("meta/",   ExternalJobsMetaView.as_view(),  name="external-jobs-meta"),
    path("postings/<uuid:pk>/", ExternalJobPostingDetailView.as_view(), name="external-job-detail"),
]
