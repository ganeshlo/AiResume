"""We Work Remotely — free, no key, well-known remote-jobs platform.

WWR exposes RSS feeds per category. We hit several categories in parallel
to cover the full taxonomy (programming / design / devops / marketing / sales / customer-support).
"""
from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET

import requests

from ..schemas import NormalizedJob
from ._match import any_term_matches
from .base import Provider, SearchQuery

log = logging.getLogger(__name__)

# RSS feed URLs that WWR exposes.
_FEEDS = [
    ("programming",      "https://weworkremotely.com/categories/remote-programming-jobs.rss"),
    ("devops-sysadmin",  "https://weworkremotely.com/categories/remote-devops-sysadmin-jobs.rss"),
    ("design",           "https://weworkremotely.com/categories/remote-design-jobs.rss"),
    ("customer-support", "https://weworkremotely.com/categories/remote-customer-support-jobs.rss"),
    ("management",       "https://weworkremotely.com/categories/remote-product-jobs.rss"),
    ("sales-marketing",  "https://weworkremotely.com/categories/remote-sales-and-marketing-jobs.rss"),
]

# Heuristic title prefix → employment type.
_TITLE_TYPE_RE = re.compile(
    r"\b(intern(?:ship)?|part[- ]?time|contract(?:or)?|freelance|temporary|apprentice(?:ship)?)\b",
    re.I,
)
_TYPE_MAP = {
    "intern":         "INTERNSHIP",
    "internship":     "INTERNSHIP",
    "part-time":      "PART_TIME",
    "part time":      "PART_TIME",
    "parttime":       "PART_TIME",
    "contract":       "CONTRACT",
    "contractor":     "CONTRACT",
    "freelance":      "CONTRACT",
    "temporary":      "TEMPORARY",
    "apprentice":     "APPRENTICESHIP",
    "apprenticeship": "APPRENTICESHIP",
}

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (SmartHire) external-jobs-fetcher",
    "Accept":     "application/rss+xml, application/xml, text/xml",
}


def _classify_title(title: str) -> str | None:
    m = _TITLE_TYPE_RE.search(title or "")
    if not m:
        return None
    return _TYPE_MAP.get(m.group(1).lower())


class WeWorkRemotelyProvider(Provider):
    source       = "wwr"
    source_label = "We Work Remotely"

    def _fetch_feed(self, url: str) -> list[ET.Element]:
        try:
            r = requests.get(url, headers=_HEADERS, timeout=self.timeout_sec)
            r.raise_for_status()
            root = ET.fromstring(r.content)
            return root.findall(".//item")
        except (requests.RequestException, ET.ParseError) as exc:
            log.warning("[wwr] %s failed: %s", url, exc)
            return []

    def fetch(self, q: SearchQuery) -> list[NormalizedJob]:
        out: list[NormalizedJob] = []

        for _cat, url in _FEEDS:
            for item in self._fetch_feed(url):
                title       = (item.findtext("title") or "").strip()
                link        = (item.findtext("link") or "").strip()
                description = (item.findtext("description") or "").strip()
                pub_raw     = item.findtext("pubDate") or ""
                region      = (item.findtext("region") or "").strip() or "Anywhere"
                category    = (item.findtext("category") or "").strip()

                # "Company: Job Title - …" prefix convention
                if ":" in title:
                    company, _, after = title.partition(":")
                    company = company.strip()
                    title_only = after.strip()
                else:
                    company = ""
                    title_only = title

                if q.q and not any_term_matches(f"{title} {description} {category}", q.q):
                    continue

                try:
                    posted = parsedate_to_datetime(pub_raw)
                    if posted.tzinfo is None:
                        posted = posted.replace(tzinfo=timezone.utc)
                except (TypeError, ValueError):
                    posted = datetime.now(timezone.utc)

                etype = _classify_title(title_only)
                tags = [t for t in (category,) if t]

                out.append(NormalizedJob(
                    id=NormalizedJob.make_id(self.source, link.rsplit("/", 1)[-1] or link),
                    source=self.source,
                    source_label=self.source_label,
                    title=title_only or title,
                    company=company,
                    company_logo=None,
                    location=region,
                    is_remote=True,
                    country=None,
                    employment_type=etype,
                    experience_level=None,
                    description_html=description,
                    tags=tags,
                    salary_min=None, salary_max=None, salary_currency=None,
                    posted_at=posted,
                    apply_url=link,
                ))
                if len(out) >= q.limit * 2:    # collect a bit extra; aggregator caps
                    return out
        return out
