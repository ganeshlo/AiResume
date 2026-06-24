# ADR-0003 — Services Layer Pattern in Django Apps

## Status
Accepted — 2026-06-05

## Context
DRF ViewSets quickly become "fat" — mixing serialization, permissions, business rules, side-effects, and Celery dispatching. This is hard to test and reuse from management commands or async tasks.

## Decision
Each Django app **MUST** expose its business logic from a `services.py` (or `services/` package) module containing pure functions or service classes.

ViewSets perform exactly three steps:
1. Validate input via serializer
2. Delegate to a service function
3. Serialize and return the response

Read-heavy queries live in `selectors.py` (Hacksoft pattern).

## Consequences
- Services are unit-testable without Django test client.
- Same service is callable from Celery tasks, management commands, signal handlers.
- Encourages explicit transaction boundaries (`@transaction.atomic` in services).
- Slight increase in module count — acceptable trade-off.

## References
- https://github.com/HackSoftware/Django-Styleguide
