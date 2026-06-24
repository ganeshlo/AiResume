# SmartHire AI — Architecture Documentation

This directory contains the **authoritative architecture documentation** for the SmartHire AI platform. Every architectural decision MUST be reflected here before being implemented.

## 📑 Document Index

| #   | Document                                                       | Audience               |
| --- | -------------------------------------------------------------- | ---------------------- |
| 01  | [Project Structure](./01-project-structure.md)                 | All Engineers          |
| 02  | [Module-Level Structure](./02-module-structure.md)             | Backend / Frontend Eng |
| 03  | [Database Design](./03-database-design.md)                     | Backend / DBA          |
| 04  | [API Architecture](./04-api-architecture.md)                   | Full-stack             |
| 05  | [Security Architecture](./05-security-architecture.md)         | Security / DevOps      |
| 06  | [AI Architecture](./06-ai-architecture.md)                     | ML / Backend           |
| 07  | [Deployment Architecture](./07-deployment-architecture.md)     | DevOps / SRE           |

## 🧭 How to read

1. Start with **01-project-structure** for the bird's-eye view.
2. Move to **02-module-structure** to see how each app is internally organised.
3. **03 → 07** can be read independently based on your role.

## 🏛️ Architectural Principles

The platform is governed by 7 non-negotiable principles:

1. **Separation of Concerns** — UI ⟂ API ⟂ Domain ⟂ AI ⟂ Persistence
2. **API-First** — Every capability is exposed via a versioned REST contract before any UI is built
3. **Stateless Services** — Horizontally scalable; all state in Postgres/Redis/S3
4. **Async by Default for AI** — LLM / embedding calls are queued via Celery, never blocking HTTP
5. **Defence in Depth** — Authn → Authz → Throttling → Input validation → Output encoding
6. **Observability First-class** — Structured logs, traces, metrics from day 1
7. **Twelve-Factor Compliant** — Config via env, immutable releases, disposability

## 📐 Architectural Decision Records (ADR)

Significant decisions live under [`./adr/`](./adr/) using the MADR template. See `adr/0001-record-architecture-decisions.md`.
