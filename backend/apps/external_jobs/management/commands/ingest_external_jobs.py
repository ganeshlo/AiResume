"""Fetch fresh external jobs and notify students about new postings.

Run on demand or from cron / Celery beat:

    python manage.py ingest_external_jobs
    python manage.py ingest_external_jobs -q "data analyst" -q "devops" --max-notify 5
"""
from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.external_jobs.providers import SearchQuery
from apps.external_jobs.services import aggregate, ingest_and_notify

DEFAULT_QUERIES = [
    "software developer",
    "data analyst",
    "frontend developer",
    "backend developer",
    "python developer",
    "machine learning",
]


class Command(BaseCommand):
    help = "Fetch fresh external jobs from all providers and notify students about new postings."

    def add_arguments(self, parser):
        parser.add_argument(
            "-q", "--query", action="append", dest="queries",
            help="Search term (repeatable). Defaults to a built-in set.",
        )
        parser.add_argument("--location", default="", help="Optional location filter.")
        parser.add_argument("--max-days-old", type=int, default=7, help="Freshness window (days).")
        parser.add_argument(
            "--max-notify", type=int, default=10,
            help="Max number of NEW jobs to notify students about per run (0 = all).",
        )
        parser.add_argument(
            "--official-only", action="store_true",
            help="Only pull from official company career pages (Greenhouse/Lever/Ashby).",
        )

    def handle(self, *args, **opts):
        queries = opts.get("queries") or DEFAULT_QUERIES
        official_only = opts.get("official_only", False)

        merged: dict[str, dict] = {}
        for term in queries:
            res = aggregate(
                SearchQuery(
                    q=term,
                    location=opts["location"],
                    max_days_old=opts["max_days_old"],
                    limit=100,
                ),
                official_only=official_only,
            )
            results = res.get("results", [])
            for d in results:
                merged[d["id"]] = d
            self.stdout.write(f"  · '{term}': {len(results)} results")

        if not merged:
            self.stdout.write(self.style.WARNING(
                "No external jobs fetched. Some providers need API keys "
                "(EXTERNAL_JOBS_* settings); free providers should still return data."
            ))
            return

        stats = ingest_and_notify(list(merged.values()), max_notify=opts["max_notify"])
        self.stdout.write(self.style.SUCCESS(
            f"Fetched {len(merged)} unique jobs · persisted {stats['persisted']} new · "
            f"notified students about {stats['notified']}."
        ))
