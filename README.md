# SmartHire AI — AI-Powered Resume Screening & Recruitment Platform

[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![Django](https://img.shields.io/badge/django-5.0+-green.svg)](https://www.djangoproject.com/)
[![React](https://img.shields.io/badge/react-18+-61dafb.svg)](https://reactjs.org/)
[![PostgreSQL](https://img.shields.io/badge/postgresql-15+-336791.svg)](https://www.postgresql.org/)
[![License](https://img.shields.io/badge/license-Proprietary-red.svg)]()

> An enterprise-grade, AI-driven recruitment platform that connects **Students**, **Recruiters**, and **Administrators** through intelligent resume screening, semantic job matching, and automated candidate ranking.

---

## 🎯 Vision

SmartHire AI eliminates manual resume screening by leveraging **Large Language Models (Gemini)**, **NLP (spaCy)**, and **Semantic Embeddings (Sentence Transformers)** to deliver:

- ✅ Automated resume parsing & skill extraction
- ✅ Semantic Job ↔ Candidate matching (not just keyword)
- ✅ AI-generated resume feedback & improvement suggestions
- ✅ Bias-aware candidate ranking
- ✅ End-to-end Applicant Tracking System (ATS)

---

## 🏗️ High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      CLIENT LAYER (React SPA)                    │
│   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐       │
│   │   Student    │   │  Recruiter   │   │    Admin     │       │
│   │   Portal     │   │   Portal     │   │    Portal    │       │
│   └──────┬───────┘   └──────┬───────┘   └──────┬───────┘       │
└──────────┼──────────────────┼──────────────────┼───────────────┘
           │                  │                  │
           ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────────────────┐
│              EDGE LAYER (Nginx Reverse Proxy + WAF)              │
│                  TLS Termination · Rate Limiting                 │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTPS / JWT
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│            API LAYER (Django REST Framework + Gunicorn)          │
│  Auth │ Students │ Recruiters │ Jobs │ Applications │ Matching   │
└──────┬──────────────────────────────────────────────────┬───────┘
       │                                                  │
       ▼                                                  ▼
┌──────────────────────┐                    ┌────────────────────────┐
│   POSTGRESQL 15      │                    │   AI ENGINE SERVICE    │
│   - Primary Data     │                    │  ┌──────────────────┐  │
│   - pgvector ext.    │◄──── Embeddings ───┤  │  Gemini API      │  │
└──────────────────────┘                    │  │  spaCy NER       │  │
                                            │  │  Sentence-Trans. │  │
┌──────────────────────┐                    │  └──────────────────┘  │
│   REDIS              │◄─── Task Queue ────┤   Celery Workers       │
│   - Cache · Sessions │                    └────────────────────────┘
└──────────────────────┘                    
                                            
┌──────────────────────┐                    
│   S3 / MinIO         │   Resume PDFs · Profile Pictures           
└──────────────────────┘                    
```

---

## 🧩 Core Modules

| Module             | Purpose                                                          |
| ------------------ | ---------------------------------------------------------------- |
| **Student Portal** | Profile management, resume upload, job search, AI feedback       |
| **Recruiter Portal** | Job posting, candidate pipeline, AI-ranked shortlists          |
| **Admin Portal**   | User & company moderation, analytics, system configuration       |
| **AI Engine**      | Resume parsing, embedding, semantic matching, LLM orchestration  |

---

## 🛠️ Technology Stack

### Frontend
- **React 18** with Functional Components & Hooks
- **React Router v6** for SPA routing
- **Bootstrap 5** + custom theme tokens
- **Axios** with interceptor-based auth
- **React Query / TanStack Query** for server state

### Backend
- **Django 5.0** + **Django REST Framework**
- **SimpleJWT** for token-based authentication
- **Celery** + **Redis** for async tasks
- **Channels** (optional WebSockets for live notifications)

### Database
- **PostgreSQL 15** with the **pgvector** extension for embeddings
- **Redis 7** for cache & broker

### AI / ML
- **Google Gemini API** (Generative reasoning, JD generation, feedback)
- **spaCy** (NER, skill extraction, tokenization)
- **Sentence Transformers** (`all-MiniLM-L6-v2` / `multi-qa-mpnet`) for embeddings

### Infra
- **Docker** + **docker-compose** (dev)
- **Kubernetes** (prod)
- **Nginx** reverse proxy
- **GitHub Actions** CI/CD
- **AWS** (ECS / EKS / RDS / S3 / CloudFront)

---

## 📚 Documentation Index

All architecture deep-dives live in [`/docs`](./docs):

1. [Project Structure](./docs/01-project-structure.md)
2. [Module-Level Design](./docs/02-module-structure.md)
3. [Database Design (ERD + DDL)](./docs/03-database-design.md)
4. [API Architecture](./docs/04-api-architecture.md)
5. [Security Architecture](./docs/05-security-architecture.md)
6. [AI Architecture](./docs/06-ai-architecture.md)
7. [Deployment Architecture](./docs/07-deployment-architecture.md)

---

## 🚀 Quick Start (Local Development)

### Prerequisites
- Docker Desktop 4.20+
- Node.js 20+
- Python 3.11+
- Make

### Bootstrap
```bash
# 1. Clone & enter
cd aiResume

# 2. Copy env templates
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env

# 3. Bring up the full stack
make up

# 4. Run migrations & create superuser
make migrate
make superuser

# 5. (Optional) Seed demo data
make seed
```

| Service           | URL                          |
| ----------------- | ---------------------------- |
| Frontend (React)  | 3000http://localhost:        |
| Backend API       | http://localhost:8000/api/v1 |
| API Docs (Swagger)| http://localhost:8000/api/docs |
| Django Admin      | http://localhost:8000/admin  |
| MinIO Console     | http://localhost:9001        |
| Mailhog           | http://localhost:8025        |

---

## 🧪 Testing

```bash
make test            # Run all tests
make test-backend    # Pytest + coverage
make test-frontend   # Jest + React Testing Library
make lint            # Ruff + ESLint + Prettier
```

---

## 📦 Repository Layout

```
aiResume/
├── backend/           # Django + DRF API
├── frontend/          # React SPA
├── ai_services/       # Standalone AI worker (optional split)
├── infrastructure/    # Docker, K8s, Nginx, Terraform
├── docs/              # Architecture & ADRs
├── scripts/           # Operational scripts
├── docker-compose.yml
└── Makefile
```

See [docs/01-project-structure.md](./docs/01-project-structure.md) for the full tree.

---

## 🔐 Security

- JWT (Access + Refresh rotation) with short-lived access tokens
- Argon2 password hashing
- Role-Based Access Control (RBAC): `STUDENT`, `RECRUITER`, `ADMIN`
- Field-level encryption for PII (Fernet)
- Rate limiting via DRF throttling + Nginx
- OWASP Top-10 hardening — see [docs/05-security-architecture.md](./docs/05-security-architecture.md)

---

## 🤝 Contributing

1. Create a feature branch: `feat/<ticket-id>-short-desc`
2. Follow Conventional Commits
3. Run `make lint test` before pushing
4. Open a PR — at least 1 reviewer + green CI required

---

## 📄 License

Proprietary — © 2026 SmartHire AI. All rights reserved.
