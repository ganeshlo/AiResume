from django.urls import path

from .views import RecruiterAnalyticsView, StudentAnalyticsView

app_name = "analytics"

urlpatterns = [
    path("student/",   StudentAnalyticsView.as_view(),   name="student"),
    path("recruiter/", RecruiterAnalyticsView.as_view(), name="recruiter"),
]
