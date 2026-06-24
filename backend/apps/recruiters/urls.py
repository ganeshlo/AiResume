from django.urls import path

from .views import MyRecruiterProfileView, RecruiterOnboardingView

app_name = "recruiters"

urlpatterns = [
    path("me/",          MyRecruiterProfileView.as_view(),  name="me"),
    path("onboarding/",  RecruiterOnboardingView.as_view(), name="onboarding"),
]
