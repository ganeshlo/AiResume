from django.apps import AppConfig


class JobsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.jobs"
    verbose_name = "Jobs"

    def ready(self) -> None:  # pragma: no cover
        from . import signals  # noqa: F401
