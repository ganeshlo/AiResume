from rest_framework import serializers

from .models import Application, ApplicationStatusHistory, InterviewSchedule


class _JobSummarySerializer(serializers.Serializer):
    """Tiny nested representation embedded in ApplicationSerializer."""
    id       = serializers.UUIDField()
    title    = serializers.CharField()
    location = serializers.CharField(allow_blank=True, allow_null=True)
    company  = serializers.SerializerMethodField()

    def get_company(self, obj):
        c = getattr(obj, "company", None)
        return {"id": str(c.id), "name": c.name} if c else None


class _StudentSummarySerializer(serializers.Serializer):
    id         = serializers.UUIDField()
    first_name = serializers.CharField()
    last_name  = serializers.CharField()
    full_name  = serializers.SerializerMethodField()
    email      = serializers.SerializerMethodField()

    def get_full_name(self, obj) -> str:
        return f"{obj.first_name} {obj.last_name}".strip()

    def get_email(self, obj):
        return getattr(getattr(obj, "user", None), "email", None)


class ApplicationSerializer(serializers.ModelSerializer):
    """Rich shape consumed by every list/detail page on the SPA."""
    # Nested objects for display
    job     = _JobSummarySerializer(read_only=True)
    student = _StudentSummarySerializer(read_only=True)
    # Aliases the SPA reads
    match_score = serializers.DecimalField(source="score", max_digits=5, decimal_places=4, read_only=True, allow_null=True)
    created_at  = serializers.DateTimeField(source="applied_at", read_only=True)

    # Write fields — UUIDs that the FE sends. `resume` is OPTIONAL because
    # the service layer falls back to the student's primary resume.
    job_id    = serializers.UUIDField(write_only=True, required=True)
    resume_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    cover_letter = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = Application
        fields = (
            "id",
            "job", "student",
            "job_id", "resume_id",
            "cover_letter", "status",
            "score", "match_score", "score_breakdown",
            "applied_at", "created_at", "updated_at",
        )
        read_only_fields = (
            "id", "student", "status", "score", "match_score",
            "score_breakdown", "applied_at", "created_at", "updated_at",
        )


class ApplicationStatusChangeSerializer(serializers.Serializer):
    to_status = serializers.ChoiceField(choices=Application._meta.get_field("status").choices)
    note = serializers.CharField(required=False, allow_blank=True)


class ApplicationStatusHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationStatusHistory
        fields = ("id", "from_status", "to_status", "changed_by", "note", "changed_at")
        read_only_fields = fields


class InterviewSerializer(serializers.ModelSerializer):
    application_detail = serializers.SerializerMethodField()

    class Meta:
        model = InterviewSchedule
        fields = (
            "id", "application", "application_detail", "round_name", "scheduled_at",
            "duration_minutes", "mode", "meeting_link", "notes", "created_at",
        )
        read_only_fields = ("id", "application", "application_detail", "created_at")

    def get_application_detail(self, obj) -> dict:
        app = obj.application
        job = getattr(app, "job", None)
        company = getattr(job, "company", None)
        student = getattr(app, "student", None)
        return {
            "id":           str(app.id),
            "status":       app.status,
            "job_title":    getattr(job, "title", ""),
            "company":      getattr(company, "name", ""),
            "student_name": f"{getattr(student, 'first_name', '')} {getattr(student, 'last_name', '')}".strip(),
        }
