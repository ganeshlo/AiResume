from django.apps import AppConfig


class ExternalJobsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.external_jobs"
    label = "external_jobs"
    verbose_name = "External Jobs Aggregator"
