from rest_framework import serializers

from .models import Company, RecruiterProfile


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ("id", "name", "slug", "website", "industry", "size",
                  "headquarters", "description", "logo_url", "is_verified",
                  "created_at", "updated_at")
        read_only_fields = ("id", "slug", "is_verified", "created_at", "updated_at")


class RecruiterProfileSerializer(serializers.ModelSerializer):
    company = CompanySerializer(read_only=True)
    company_id = serializers.PrimaryKeyRelatedField(
        queryset=Company.objects.all(), source="company", write_only=True, required=False
    )
    email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = RecruiterProfile
        fields = ("id", "company", "company_id", "first_name", "last_name", "full_name",
                  "designation", "phone", "avatar_url", "is_company_admin",
                  "email", "created_at", "updated_at")
        read_only_fields = ("id", "is_company_admin", "email", "full_name",
                            "created_at", "updated_at")

    def get_full_name(self, obj) -> str:
        return f"{obj.first_name} {obj.last_name}".strip()


class RecruiterOnboardingSerializer(serializers.Serializer):
    """
    POST /api/v1/recruiters/onboarding/  payload contract.

    Creates Company + RecruiterProfile atomically for a freshly-registered
    recruiter who hasn't picked / created a company yet.
    """
    # recruiter (from User)
    first_name  = serializers.CharField(max_length=100)
    last_name   = serializers.CharField(max_length=100)
    designation = serializers.CharField(max_length=150, required=False, allow_blank=True)
    phone       = serializers.CharField(max_length=20,  required=False, allow_blank=True)

    # company
    company_name        = serializers.CharField(max_length=255)
    company_website     = serializers.URLField(max_length=500, required=False, allow_blank=True)
    company_industry    = serializers.CharField(max_length=100, required=False, allow_blank=True)
    company_size        = serializers.CharField(max_length=50,  required=False, allow_blank=True)
    company_headquarters = serializers.CharField(max_length=255, required=False, allow_blank=True)
    company_description = serializers.CharField(required=False, allow_blank=True)
