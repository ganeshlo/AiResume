"""Curated list of companies whose careers we mirror directly from
their ATS (Applicant Tracking System) public API.

Format: (slug, ats_provider)
    ats_provider ∈ {"greenhouse", "lever", "ashby"}

These are PUBLIC company-board endpoints — no key required.
Each company self-publishes its open roles here; the SPA hits the
*real* Apply link on the company's career page.

If a slug 404s the company just gets skipped silently (companies
sometimes rename their board).
"""
from __future__ import annotations

# ────────────────────────────────────────────────────────────
# Greenhouse — by far the most-used ATS in tech
#   Public board:  https://boards.greenhouse.io/<slug>
#   API:           https://boards-api.greenhouse.io/v1/boards/<slug>/jobs?content=true
# ────────────────────────────────────────────────────────────
GREENHOUSE_COMPANIES: list[str] = [
    # Big tech / unicorns
    "airbnb", "stripe", "robinhood", "coinbase", "pinterest", "reddit",
    "doordash", "instacart", "lyft", "webflow", "duolingo", "patreon",
    "github", "gitlab", "twitch", "discord", "datadog", "snowflake",
    "elastic", "mongodb", "hashicorp", "twilio", "asana", "figma",
    "miro", "samsara", "checkr", "1password",
    # AI / ML
    "openai", "anthropic", "scaleai", "huggingface", "cohere", "runway",
    "perplexityai", "elevenlabs", "characterai", "mistralai",
    # Fintech
    "ramp", "mercury", "brex", "wise", "plaid", "wealthsimple",
    "affirm", "chime", "blockchaincom",
    # DevTools / Infra
    "vercel", "supabase", "render", "fly", "planetscale",
    "neondatabase", "modal", "anduril", "warp", "browserbase",
    # Consumer / Marketplace
    "instabase", "instacart", "kickstarter", "vimeo", "soundcloud",
    "discord", "duolingo", "remotecom", "deel",
]

# ────────────────────────────────────────────────────────────
# Lever
#   Public board:  https://jobs.lever.co/<slug>
#   API:           https://api.lever.co/v0/postings/<slug>?mode=json
# ────────────────────────────────────────────────────────────
LEVER_COMPANIES: list[str] = [
    "netflix", "spotify", "shopify", "yelp", "eventbrite", "mixpanel",
    "loom", "ramp", "betterup", "automattic", "patreon",
    "newrelic", "matterport", "kraken", "blockchain",
    "bluecore", "boldcommerce", "convoy", "fanatics", "humu",
    "khanacademy", "showmax", "snyk",
]

# ────────────────────────────────────────────────────────────
# Ashby — fast-growing among AI/devtools startups
#   Public board:  https://jobs.ashbyhq.com/<slug>
#   API:           https://api.ashbyhq.com/posting-api/job-board/<slug>?includeCompensation=true
# ────────────────────────────────────────────────────────────
ASHBY_COMPANIES: list[str] = [
    "linear", "posthog", "replit", "mercury", "ramp", "watershed",
    "openphone", "vanta", "warp", "browserbase", "anthropic",
    "perplexityai", "modal", "ashbyhq", "elevenlabs", "deel",
    "stack-ai", "scale-ai", "windsurf", "augment",
]


def all_company_boards() -> list[tuple[str, str]]:
    """Flat list of (slug, ats_provider) tuples — deduplicated."""
    seen: set[tuple[str, str]] = set()
    rows: list[tuple[str, str]] = []
    for slug in GREENHOUSE_COMPANIES:
        k = (slug, "greenhouse")
        if k not in seen:
            seen.add(k); rows.append(k)
    for slug in LEVER_COMPANIES:
        k = (slug, "lever")
        if k not in seen:
            seen.add(k); rows.append(k)
    for slug in ASHBY_COMPANIES:
        k = (slug, "ashby")
        if k not in seen:
            seen.add(k); rows.append(k)
    return rows
