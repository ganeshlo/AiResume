from django.urls import path

from .views import MatchesForJobView, MatchesForStudentView, RecomputeMatchesView

app_name = "matching"

urlpatterns = [
    path("job/<uuid:job_id>/",         MatchesForJobView.as_view(),      name="job"),
    path("student/<uuid:student_id>/", MatchesForStudentView.as_view(),  name="student"),
    path("recompute/",                 RecomputeMatchesView.as_view(),   name="recompute"),
]
