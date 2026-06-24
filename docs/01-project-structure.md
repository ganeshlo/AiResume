# 01 — Project Structure

> Complete monorepo layout. Every file path mentioned anywhere else in the documentation is rooted here.

## 🌳 Top-Level Tree

```
aiResume/
├── README.md
├── Makefile
├── .gitignore
├── .env.example
├── docker-compose.yml                  # Local development orchestration
├── docker-compose.prod.yml             # Production overrides
│
├── docs/                               # 📘 Architecture documentation
│   ├── README.md
│   ├── 01-project-structure.md
│   ├── 02-module-structure.md
│   ├── 03-database-design.md
│   ├── 04-api-architecture.md
│   ├── 05-security-architecture.md
│   ├── 06-ai-architecture.md
│   ├── 07-deployment-architecture.md
│   ├── adr/                            # Architecture Decision Records
│   └── diagrams/                       # PlantUML / Mermaid source
│
├── backend/                            # 🐍 Django + DRF API
│   ├── manage.py
│   ├── pyproject.toml                  # Ruff/Black/Pytest config
│   ├── Dockerfile
│   ├── .env.example
│   ├── requirements/
│   │   ├── base.txt
│   │   ├── development.txt
│   │   └── production.txt
│   ├── config/                         # Django project (settings, urls, asgi)
│   │   ├── __init__.py
│   │   ├── asgi.py
│   │   ├── wsgi.py
│   │   ├── celery.py
│   │   ├── urls.py
│   │   └── settings/
│   │       ├── __init__.py
│   │       ├── base.py
│   │       ├── development.py
│   │       ├── production.py
│   │       └── testing.py
│   ├── core/                           # Cross-cutting utilities
│   │   ├── __init__.py
│   │   ├── permissions.py
│   │   ├── pagination.py
│   │   ├── throttling.py
│   │   ├── exceptions.py
│   │   ├── middleware.py
│   │   ├── mixins.py
│   │   ├── validators.py
│   │   ├── storage.py
│   │   └── utils.py
│   ├── apps/                           # Domain modules (Django apps)
│   │   ├── __init__.py
│   │   ├── accounts/                   # Auth & User
│   │   ├── students/                   # Student profile + portal
│   │   ├── recruiters/                 # Recruiter + Company
│   │   ├── admin_portal/               # Admin operations
│   │   ├── resumes/                    # Resume CRUD + versioning
│   │   ├── jobs/                       # Job postings
│   │   ├── applications/               # Application pipeline
│   │   ├── matching/                   # Match scoring service
│   │   ├── notifications/              # Email / in-app
│   │   ├── analytics/                  # Dashboards
│   │   └── ai_engine/                  # AI orchestration
│   ├── fixtures/                       # Seed data
│   └── tests/                          # End-to-end tests
│
├── frontend/                           # ⚛️ React SPA
│   ├── package.json
│   ├── vite.config.js
│   ├── index.html
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── .env.example
│   ├── public/
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── api/                        # Axios clients
│       ├── assets/
│       ├── components/                 # Shared dumb components
│       ├── features/                   # Feature-sliced design
│       │   ├── auth/
│       │   ├── student/
│       │   ├── recruiter/
│       │   └── admin/
│       ├── hooks/
│       ├── context/
│       ├── layouts/
│       ├── pages/
│       ├── routes/
│       ├── store/                      # Redux Toolkit / Zustand
│       ├── styles/
│       └── utils/
│
├── ai_services/                        # 🤖 Optional standalone AI worker
│   ├── README.md
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── pyproject.toml
│   ├── app/
│   │   ├── __init__.py
│   │   ├── parsers/                    # PDF, DOCX text extraction
│   │   ├── extractors/                 # spaCy skill extraction
│   │   ├── embeddings/                 # SentenceTransformer wrapper
│   │   ├── matchers/                   # Cosine + business rules
│   │   ├── llm/                        # Gemini wrapper
│   │   ├── pipelines/                  # End-to-end orchestration
│   │   └── tasks.py                    # Celery tasks
│   └── tests/
│
├── infrastructure/                     # 🚢 Deployment & infra-as-code
│   ├── docker/
│   │   ├── backend.Dockerfile
│   │   ├── frontend.Dockerfile
│   │   └── ai.Dockerfile
│   ├── nginx/
│   │   ├── nginx.conf
│   │   └── conf.d/
│   ├── kubernetes/
│   │   ├── namespaces/
│   │   ├── backend/
│   │   ├── frontend/
│   │   ├── ai/
│   │   ├── postgres/
│   │   ├── redis/
│   │   ├── ingress/
│   │   └── monitoring/
│   ├── terraform/                      # AWS infra (VPC, RDS, S3, etc.)
│   │   ├── modules/
│   │   └── environments/
│   │       ├── dev/
│   │       ├── staging/
│   │       └── prod/
│   └── github-actions/                 # Reusable CI workflows
│
├── scripts/                            # 🛠️ Operational helpers
│   ├── bootstrap.sh
│   ├── db_backup.sh
│   ├── load_skills_taxonomy.py
│   └── reindex_embeddings.py
│
└── .github/
    └── workflows/
        ├── ci-backend.yml
        ├── ci-frontend.yml
        ├── ci-ai.yml
        └── cd-deploy.yml
```

## 📦 Why Monorepo?

| Reason                | Benefit                                                       |
| --------------------- | ------------------------------------------------------------- |
| **Atomic changes**    | A single PR can touch API + UI + infra contracts              |
| **Shared tooling**    | One Makefile, one CI, consistent linting                      |
| **Shared docs**       | Architecture lives next to code; can't drift                  |
| **Easier onboarding** | `git clone` → `make up` → running stack                       |

## 🧱 Layered Boundaries

```
┌──────────────────────────────────────────────────────────────┐
│  Presentation (frontend/, Django Admin, browsable API)        │
├──────────────────────────────────────────────────────────────┤
│  Interface     (backend/apps/*/views.py, serializers.py)      │
├──────────────────────────────────────────────────────────────┤
│  Application   (backend/apps/*/services.py)                   │
├──────────────────────────────────────────────────────────────┤
│  Domain        (backend/apps/*/models.py, domain.py)          │
├──────────────────────────────────────────────────────────────┤
│  Infrastructure (backend/core/, ai_services/, db, queue)      │
└──────────────────────────────────────────────────────────────┘
```

**Dependency Rule:** outer layers may depend on inner layers, **never** the reverse.

## 🗂️ Naming Conventions

| Item                | Convention                | Example                          |
| ------------------- | ------------------------- | -------------------------------- |
| Python modules      | `snake_case`              | `match_service.py`               |
| Django apps         | `snake_case` (plural)     | `apps.applications`              |
| React components    | `PascalCase.jsx`          | `JobCard.jsx`                    |
| React hooks         | `useCamelCase.js`         | `useAuthUser.js`                 |
| URL paths           | `kebab-case`              | `/api/v1/job-postings/`          |
| Env variables       | `UPPER_SNAKE_CASE`        | `GEMINI_API_KEY`                 |
| DB tables           | `snake_case` (plural)     | `job_applications`               |
| Branches            | `<type>/<ticket>-<slug>`  | `feat/SH-123-resume-upload`      |

---

⏭️ **Next:** [02 — Module-Level Structure](./02-module-structure.md)
