from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.jobs.models import Job
from apps.students.models import StudentProfile
from core.permissions import IsAdmin, IsRecruiter

from .services import top_candidates_for_job, top_jobs_for_student


class MatchesForJobView(APIView):
    permission_classes = [IsAuthenticated, IsRecruiter]

    def get(self, request, job_id):
        job = Job.objects.get(pk=job_id, company=request.user.recruiter_profile.company)
        return Response({"data": top_candidates_for_job(job)})


class MatchesForStudentView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, student_id):
        student = StudentProfile.objects.get(pk=student_id)
        return Response({"data": top_jobs_for_student(student)})


class RecomputeMatchesView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        from .tasks import bulk_rematch_job_task
        job_id = request.data.get("job_id")
        if not job_id:
            return Response({"detail": "job_id required"}, status=status.HTTP_400_BAD_REQUEST)
        bulk_rematch_job_task.delay(job_id)
        return Response({"detail": "queued"}, status=status.HTTP_202_ACCEPTED)
