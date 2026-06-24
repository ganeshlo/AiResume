# ADR-0001 — Record Architecture Decisions

## Status
Accepted — 2026-06-05

## Context
We need to record architecturally significant decisions for SmartHire AI so that the rationale survives team turnover.

## Decision
We will use **Markdown Architecture Decision Records** (MADR template) committed to `docs/adr/`.

Each ADR is **immutable** once accepted. Changes are made by superseding ADRs.

## Consequences
- Architecture intent is versioned alongside code.
- New engineers can read ADRs to understand "why".
- PRs that violate an ADR must either justify the deviation or supersede it.
