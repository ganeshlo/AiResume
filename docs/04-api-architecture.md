# 04 — API Architecture

> RESTful, versioned, JWT-secured. Documented via **OpenAPI 3.1** (drf-spectacular).

## 🎯 Design Principles

1. **Versioned** — `/api/v1/...` (v2 will live in parallel)
2. **Resource-oriented** URLs (nouns, not verbs)
3. **Stateless** — every request carries JWT
4. **Consistent envelopes** for errors & pagination
5. **HATEOAS-light** — pagination uses `next` / `previous` URLs
6. **Idempotent** PUT/DELETE; **safe** GET
7. **Strict input validation** via serializers
8. **OpenAPI auto-generated** — single source of truth

## 🌐 Base URL & Routing

```
https://api.smarthire.ai/api/v1/...
```

| Prefix                   | Owner App           |
| ------------------------ | ------------------- |
| `/auth/`                 | accounts            |
| `/students/`             | students            |
| `/recruiters/`           | recruiters          |
| `/companies/`            | recruiters          |
| `/admin/`                | admin_portal        |
| `/jobs/`                 | jobs                |
| `/resumes/`              | resumes             |
| `/applications/`         | applications        |
| `/matches/`              | matching            |
| `/notifications/`        | notifications       |
| `/ai/`                   | ai_engine           |
| `/analytics/`            | analytics           |
| `/health/`, `/ready/`    | core                |

## 📋 Full Endpoint Catalog

### Authentication (`/auth/`)
| Method | Path                       | Purpose                            | Auth |
| ------ | -------------------------- | ---------------------------------- | ---- |
| POST   | `/auth/register/`          | Register (role in body)            | ✖    |
| POST   | `/auth/login/`             | Email + password → tokens          | ✖    |
| POST   | `/auth/logout/`            | Revoke refresh                     | ✔    |
| POST   | `/auth/token/refresh/`     | Rotate access token                | ✖    |
| POST   | `/auth/verify-email/`      | Confirm email                      | ✖    |
| POST   | `/auth/password/forgot/`   | Send reset link                    | ✖    |
| POST   | `/auth/password/reset/`    | Reset via token                    | ✖    |
| POST   | `/auth/password/change/`   | Authenticated change               | ✔    |
| GET    | `/auth/me/`                | Current user profile               | ✔    |

### Students (`/students/`)
| Method | Path                                          | Auth/Role     |
| ------ | --------------------------------------------- | ------------- |
| GET    | `/students/me/`                               | STUDENT       |
| PATCH  | `/students/me/`                               | STUDENT       |
| GET    | `/students/me/dashboard/`                     | STUDENT       |
| GET    | `/students/me/recommendations/`               | STUDENT       |
| POST   | `/students/me/educations/`                    | STUDENT       |
| PATCH  | `/students/me/educations/{id}/`               | STUDENT       |
| DELETE | `/students/me/educations/{id}/`               | STUDENT       |
| POST   | `/students/me/experiences/`                   | STUDENT       |
| POST   | `/students/me/projects/`                      | STUDENT       |
| POST   | `/students/me/certifications/`                | STUDENT       |
| POST   | `/students/me/skills/`                        | STUDENT       |
| GET    | `/students/{id}/`                             | RECRUITER, ADMIN |

### Recruiters & Companies (`/recruiters/`, `/companies/`)
| Method | Path                                          | Auth/Role           |
| ------ | --------------------------------------------- | ------------------- |
| GET    | `/recruiters/me/`                             | RECRUITER           |
| PATCH  | `/recruiters/me/`                             | RECRUITER           |
| GET    | `/recruiters/me/team/`                        | RECRUITER           |
| POST   | `/recruiters/me/team/invite/`                 | RECRUITER (Admin)   |
| GET    | `/companies/`                                 | Public              |
| POST   | `/companies/`                                 | RECRUITER           |
| GET    | `/companies/{slug}/`                          | Public              |
| PATCH  | `/companies/{slug}/`                          | RECRUITER (Owner)   |
| POST   | `/companies/{slug}/verify/`                   | ADMIN               |

### Jobs (`/jobs/`)
| Method | Path                                          | Auth/Role     |
| ------ | --------------------------------------------- | ------------- |
| GET    | `/jobs/`                                      | Public        |
| GET    | `/jobs/{id}/`                                 | Public        |
| POST   | `/jobs/`                                      | RECRUITER     |
| PATCH  | `/jobs/{id}/`                                 | RECRUITER     |
| DELETE | `/jobs/{id}/`                                 | RECRUITER     |
| POST   | `/jobs/{id}/publish/`                         | RECRUITER     |
| POST   | `/jobs/{id}/close/`                           | RECRUITER     |
| POST   | `/jobs/ai/generate-description/`              | RECRUITER     |
| GET    | `/jobs/{id}/candidates/`                      | RECRUITER     |
| GET    | `/jobs/search/`                               | Public        |

### Resumes (`/resumes/`)
| Method | Path                                          | Auth/Role          |
| ------ | --------------------------------------------- | ------------------ |
| GET    | `/resumes/`                                   | STUDENT (own)      |
| POST   | `/resumes/`                                   | STUDENT (multipart) |
| GET    | `/resumes/{id}/`                              | STUDENT, RECRUITER |
| DELETE | `/resumes/{id}/`                              | STUDENT (own)      |
| POST   | `/resumes/{id}/set-primary/`                  | STUDENT            |
| GET    | `/resumes/{id}/parsed/`                       | STUDENT, RECRUITER |
| POST   | `/resumes/{id}/feedback/`                     | STUDENT            |

### Applications (`/applications/`)
| Method | Path                                              | Auth/Role          |
| ------ | ------------------------------------------------- | ------------------ |
| GET    | `/applications/`                                  | STUDENT (own)      |
| POST   | `/applications/`                                  | STUDENT            |
| GET    | `/applications/{id}/`                             | STUDENT, RECRUITER |
| POST   | `/applications/{id}/withdraw/`                    | STUDENT            |
| PATCH  | `/applications/{id}/status/`                      | RECRUITER          |
| GET    | `/applications/{id}/history/`                     | STUDENT, RECRUITER |
| POST   | `/applications/{id}/interviews/`                  | RECRUITER          |

### Matching (`/matches/`)
| Method | Path                                              | Auth/Role |
| ------ | ------------------------------------------------- | --------- |
| GET    | `/matches/student/{id}/`                          | RECRUITER, ADMIN |
| GET    | `/matches/job/{id}/`                              | RECRUITER |
| POST   | `/matches/recompute/`                             | ADMIN     |

### AI (`/ai/`)
| Method | Path                                              | Auth/Role |
| ------ | ------------------------------------------------- | --------- |
| POST   | `/ai/resume/feedback/`                            | STUDENT   |
| POST   | `/ai/jd/generate/`                                | RECRUITER |
| POST   | `/ai/jd/improve/`                                 | RECRUITER |
| POST   | `/ai/interview/questions/`                        | RECRUITER |
| GET    | `/ai/skills/suggest/?q=`                          | Auth      |

### Admin (`/admin/`)
| Method | Path                                              | Auth/Role |
| ------ | ------------------------------------------------- | --------- |
| GET    | `/admin/users/`                                   | ADMIN     |
| PATCH  | `/admin/users/{id}/`                              | ADMIN     |
| POST   | `/admin/users/{id}/disable/`                      | ADMIN     |
| GET    | `/admin/companies/pending/`                       | ADMIN     |
| POST   | `/admin/companies/{id}/verify/`                   | ADMIN     |
| GET    | `/admin/moderation/queue/`                        | ADMIN     |
| GET    | `/admin/audit-logs/`                              | ADMIN     |
| GET    | `/admin/system/health/`                           | ADMIN     |
| GET    | `/admin/analytics/overview/`                      | ADMIN     |

### Notifications (`/notifications/`)
| Method | Path                                              | Auth/Role |
| ------ | ------------------------------------------------- | --------- |
| GET    | `/notifications/`                                 | Auth      |
| POST   | `/notifications/{id}/mark-read/`                  | Auth      |
| POST   | `/notifications/mark-all-read/`                   | Auth      |
| GET    | `/notifications/preferences/`                     | Auth      |
| PATCH  | `/notifications/preferences/`                     | Auth      |

---

## 📨 Standard Response Envelopes

### Success (single)
```json
{
  "data": { "id": "uuid", "title": "..." },
  "meta": { "request_id": "uuid" }
}
```

### Success (collection — paginated)
```json
{
  "data": [ ... ],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total_pages": 12,
    "total_count": 231,
    "next": "https://.../?page=2",
    "previous": null
  },
  "meta": { "request_id": "uuid" }
}
```

### Error
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid input.",
    "details": [
      { "field": "email", "message": "Already taken." }
    ]
  },
  "meta": { "request_id": "uuid" }
}
```

### Error Code Catalog
| HTTP | code                       | When                                  |
| ---- | -------------------------- | ------------------------------------- |
| 400  | `VALIDATION_ERROR`         | Serializer / business rule failed     |
| 401  | `UNAUTHENTICATED`          | No / invalid token                    |
| 403  | `PERMISSION_DENIED`        | Role / ownership check failed         |
| 404  | `NOT_FOUND`                | Resource missing                      |
| 409  | `CONFLICT`                 | Duplicate / FSM violation             |
| 422  | `UNPROCESSABLE`            | Semantically invalid                  |
| 429  | `RATE_LIMITED`             | Throttle hit                          |
| 500  | `INTERNAL_ERROR`           | Unexpected                            |
| 503  | `AI_SERVICE_UNAVAILABLE`   | Gemini / model down                   |

## 🧱 DRF Building Blocks

```
backend/core/
├── pagination.py          # StandardPagination(PageNumberPagination)
├── exceptions.py          # custom_exception_handler -> standard envelope
├── throttling.py          # AnonRateThrottle, AuthRateThrottle, AIEngineThrottle
├── permissions.py         # IsOwner, IsRecruiterOfJob, IsAdmin
└── renderers.py           # EnvelopeJSONRenderer (wraps `data`)
```

## 🔐 Authentication Flow (JWT)

```
┌────────┐   POST /auth/login                ┌────────┐
│ Client │──────────────────────────────────▶│  API   │
│        │◀──── {access(15m), refresh(7d)}───│        │
└───┬────┘                                   └────────┘
    │                                              ▲
    │  Authorization: Bearer <access>              │
    │─────────────────────────────────────────────▶│  request
    │                                              │
    │  When access expires (401):                  │
    │  POST /auth/token/refresh   {refresh}        │
    │◀── new {access[, refresh*]} ─ rotation ──────│
    └──────────────────────────────────────────────┘
```

- **Access TTL:** 15 min
- **Refresh TTL:** 7 days (rotating + reuse detection)
- **Storage:** access in memory, refresh in HttpOnly Secure cookie (preferred) **or** secure localStorage with CSP
- **Revocation:** blacklist via `rest_framework_simplejwt.token_blacklist`

## 🚦 Throttling Tiers

| Scope                    | Rate                       |
| ------------------------ | -------------------------- |
| Anonymous (global)       | 30 / min                   |
| Authenticated (global)   | 120 / min                  |
| `/auth/login/`           | 5 / min / IP               |
| `/ai/*`                  | 20 / min / user            |
| `/resumes/` POST upload  | 10 / hour / user           |

## 📜 Versioning Strategy

- URL-based: `/api/v1/`, `/api/v2/`
- Breaking changes require a new major version + 6-month deprecation window
- Non-breaking additions (new endpoints, optional fields) ship in current version
- `Deprecation` and `Sunset` headers emitted on deprecated endpoints

## 🧪 Contract Testing

- `drf-spectacular` generates `openapi.yaml` at build time
- **Schemathesis** runs property-based tests against the spec in CI
- Frontend types generated from the same spec with `openapi-typescript`

## 📊 Observability per Request

Every request adds:
- `X-Request-ID` header (uuid4) — propagated to logs, Celery tasks, downstream HTTP
- Structured log with `user_id`, `route`, `status`, `latency_ms`
- Prometheus histogram `http_request_duration_seconds{route,method,status}`

---

⏭️ **Next:** [05 — Security Architecture](./05-security-architecture.md)
