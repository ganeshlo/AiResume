# SmartHire AI — Backend (Django + DRF)

The API layer of SmartHire AI.

## Stack
- Python 3.11
- Django 5.0
- Django REST Framework
- SimpleJWT
- Celery + Redis
- PostgreSQL 15 + pgvector
- spaCy, Sentence Transformers, google-generativeai (Gemini)

## Layout
```
backend/
├── manage.py
├── pyproject.toml
├── Dockerfile
├── requirements/
├── config/             # Django project (settings, urls, asgi, celery)
├── core/               # Cross-cutting utilities
├── apps/               # Domain modules
└── tests/              # End-to-end tests
```

See [`docs/01-project-structure.md`](../docs/01-project-structure.md) and [`docs/02-module-structure.md`](../docs/02-module-structure.md) for the complete breakdown.

## Local Dev (without docker)
```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements/development.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

For the recommended docker workflow, see the root `Makefile`.
