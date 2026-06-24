from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsRecruiter, IsStudent

from .selectors import recruiter_dashboard, student_dashboard


class StudentAnalyticsView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get(self, request):
        sp = getattr(request.user, "student_profile", None)
        if sp is None:
            raise NotFound({"code": "STUDENT_PROFILE_MISSING",
                            "message": "Student profile not initialised."})
        return Response(student_dashboard(sp))


class RecruiterAnalyticsView(APIView):
    permission_classes = [IsAuthenticated, IsRecruiter]

    def get(self, request):
        rp = getattr(request.user, "recruiter_profile", None)
        if rp is None:
            raise NotFound({"code": "RECRUITER_NOT_ONBOARDED",
                            "message": "Recruiter profile not set up yet. Complete onboarding."})
        return Response(recruiter_dashboard(rp.company))
