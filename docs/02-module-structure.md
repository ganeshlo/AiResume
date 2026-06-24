# 02 — Module-Level Structure

> Micro-level breakdown of every Django app and every React feature slice.

## 🎯 Django App Anatomy (Standard Template)

Every app in `backend/apps/` follows this contract:

```
apps/<module_name>/
├── __init__.py
├── apps.py                 # AppConfig + ready() signals
├── admin.py                # Django admin registration
├── models.py               # ORM models  (domain entities)
├── managers.py             # Custom QuerySets / Managers
├── serializers.py          # DRF input/output schemas
├── views.py                # ViewSets / APIViews
├── urls.py                 # Router registration
├── permissions.py          # Object-level permissions
├── filters.py              # django-filter FilterSets
├── services.py             # ⭐ Business logic (pure, testable)
├── selectors.py            # ⭐ Read-only queries (pure)
├── tasks.py                # Celery tasks
├── signals.py              # post_save etc.
├── validators.py           # Custom validators
├── exceptions.py           # Domain-specific errors
├── constants.py            # Enums / choices
├── migrations/
└── tests/
    ├── __init__.py
    ├── factories.py        # factory_boy
    ├── test_models.py
    ├── test_services.py
    ├── test_views.py
    └── test_tasks.py
```

> **`services.py` vs `views.py`** — Views must NEVER contain business logic. They only:
> 1. Validate input (serializer)  
> 2. Call a service  
> 3. Serialize the response  

This makes services reusable from Celery, management commands, and other apps.

---

## 🧩 Module Catalog

### 1. `apps.accounts` — Identity & Auth

```
accounts/
├── models.py
│   ├── User(AbstractBaseUser)        # role, email, is_verified
│   ├── UserProfile                   # phone, avatar, dob
│   └── EmailVerificationToken
├── serializers/
│   ├── auth.py                       # LoginSerializer, RegisterSerializer
│   ├── user.py                       # UserSerializer
│   └── password.py                   # PasswordReset/Change
├── views/
│   ├── auth.py                       # /login /logout /refresh /register
│   ├── me.py                         # /me endpoints
│   └── password.py
├── services/
│   ├── auth_service.py               # register, verify_email, login
│   └── token_service.py              # JWT issue / revoke
├── permissions.py                    # IsStudent, IsRecruiter, IsAdmin
└── urls.py
```

**Roles enum (`constants.py`):**
```python
class UserRole(models.TextChoices):
    STUDENT   = "STUDENT",   "Student"
    RECRUITER = "RECRUITER", "Recruiter"
    ADMIN     = "ADMIN",     "Administrator"
```

---

### 2. `apps.students` — Student Portal

```
students/
├── models.py
│   ├── StudentProfile (1↔1 User)
│   ├── Education
│   ├── Experience
│   ├── Project
│   ├── Skill (M2M with taxonomy)
│   └── Certification
├── serializers/
│   ├── profile.py
│   ├── education.py
│   └── nested.py
├── views/
│   ├── profile.py                    # /students/me
│   ├── dashboard.py                  # /students/me/dashboard
│   └── recommendations.py            # AI-driven job recs
├── services/
│   ├── profile_service.py
│   └── recommendation_service.py     # delegates to ai_engine
└── urls.py
```

**Endpoints:**
| Method | Path                                  | Purpose                      |
| ------ | ------------------------------------- | ---------------------------- |
| GET    | `/api/v1/students/me/`                | Current student profile      |
| PATCH  | `/api/v1/students/me/`                | Update profile               |
| GET    | `/api/v1/students/me/dashboard/`      | KPIs                         |
| GET    | `/api/v1/students/me/recommendations/`| AI-ranked jobs               |
| POST   | `/api/v1/students/me/educations/`     | Add education entry          |

---

### 3. `apps.recruiters` — Recruiter Portal

```
recruiters/
├── models.py
│   ├── Company
│   ├── RecruiterProfile (1↔1 User, FK Company)
│   └── TeamMember
├── serializers/
├── views/
│   ├── company.py
│   ├── recruiter.py
│   ├── pipeline.py                   # candidate pipeline
│   └── analytics.py
├── services/
│   ├── company_service.py
│   └── pipeline_service.py
└── urls.py
```

**Key flows:** create company → invite team → post jobs → view pipeline → shortlist.

---

### 4. `apps.admin_portal` — Administration

```
admin_portal/
├── models.py
│   ├── AuditLog
│   ├── PlatformSetting
│   └── ContentModeration
├── views/
│   ├── users.py                      # CRUD all users
│   ├── companies.py                  # Verify companies
│   ├── moderation.py                 # Flagged content
│   ├── audit_logs.py
│   └── system_health.py
├── services/
│   └── moderation_service.py
└── urls.py
```

---

### 5. `apps.resumes` — Resume Management

```
resumes/
├── models.py
│   ├── Resume                        # student, file, version
│   ├── ParsedResume                  # raw_text, sections (JSON)
│   └── ResumeEmbedding               # vector(384)
├── serializers/
├── views/
│   ├── resume.py                     # upload/list/delete
│   └── feedback.py                   # AI feedback
├── services/
│   ├── upload_service.py
│   └── feedback_service.py
├── tasks.py                          # parse_resume, embed_resume
└── urls.py
```

**Upload flow:**
1. Multipart POST → store in S3 → row in `Resume`
2. Enqueue Celery task `parse_resume(resume_id)`
3. Worker extracts text → spaCy NER → save `ParsedResume`
4. Enqueue `embed_resume(resume_id)`
5. Worker generates embedding → upserts `ResumeEmbedding`

---

### 6. `apps.jobs` — Job Postings

```
jobs/
├── models.py
│   ├── Job                           # FK Company, FK Recruiter
│   ├── JobSkillRequirement
│   └── JobEmbedding                  # vector(384)
├── serializers/
├── views/
│   ├── job.py                        # CRUD
│   ├── search.py                     # filtering / search
│   └── ai_assist.py                  # AI-generate description
├── services/
│   ├── job_service.py
│   └── search_service.py
├── filters.py                        # location, salary, skills...
├── tasks.py                          # embed_job
└── urls.py
```

---

### 7. `apps.applications` — Application Pipeline

```
applications/
├── models.py
│   ├── Application                   # status, score, FK Student, FK Job
│   ├── ApplicationStatusHistory
│   └── InterviewSchedule
├── serializers/
├── views/
│   ├── application.py                # student perspective
│   └── pipeline.py                   # recruiter perspective
├── services/
│   ├── application_service.py
│   └── status_transition_service.py  # FSM
├── constants.py
│   └── ApplicationStatus  (APPLIED, SCREENING, SHORTLISTED, INTERVIEW, OFFER, REJECTED, HIRED, WITHDRAWN)
└── urls.py
```

**State machine:**
```
APPLIED → SCREENING → SHORTLISTED → INTERVIEW → OFFER → HIRED
   ↓          ↓             ↓            ↓        ↓
REJECTED  REJECTED      REJECTED      REJECTED  REJECTED
   ↑          ↑             ↑            ↑        ↑
       (WITHDRAWN can fire from any non-terminal state)
```

---

### 8. `apps.matching` — Match Scoring

```
matching/
├── models.py
│   ├── MatchScore                    # student, job, score, breakdown(JSON)
│   └── MatchRunLog
├── services/
│   ├── match_service.py              # orchestrates
│   └── scoring_strategies.py         # pluggable strategies
├── tasks.py                          # bulk_rematch
└── urls.py
```

**Score breakdown (JSON):**
```json
{
  "semantic_similarity": 0.82,
  "skill_overlap": 0.74,
  "experience_match": 0.65,
  "education_match": 0.90,
  "location_match": 1.0,
  "final_score": 0.78
}
```

---

### 9. `apps.notifications` — Notifications

```
notifications/
├── models.py
│   ├── Notification                  # user, type, payload, read_at
│   └── NotificationPreference
├── channels/
│   ├── email.py
│   ├── in_app.py
│   └── push.py                       # optional
├── services/
│   └── notification_service.py
└── tasks.py
```

---

### 10. `apps.analytics` — Dashboards

```
analytics/
├── views/
│   ├── student_analytics.py
│   ├── recruiter_analytics.py
│   └── admin_analytics.py
├── services/
│   └── metrics_service.py
└── selectors.py                      # heavy read queries
```

---

### 11. `apps.ai_engine` — AI Orchestration

```
ai_engine/
├── clients/
│   ├── gemini_client.py              # Google Gemini wrapper
│   ├── embedding_client.py           # SentenceTransformer
│   └── spacy_client.py               # NLP pipeline
├── pipelines/
│   ├── resume_pipeline.py            # parse → extract → embed
│   ├── job_pipeline.py               # normalise → embed
│   ├── matching_pipeline.py          # score
│   └── feedback_pipeline.py          # LLM feedback
├── prompts/                          # Prompt templates (versioned)
│   ├── resume_feedback.md
│   ├── jd_generation.md
│   └── interview_questions.md
├── services/
│   └── ai_service.py                 # public façade
├── exceptions.py
├── tasks.py                          # Celery entrypoints
└── tests/
```

> The `ai_engine` is the **only** module allowed to import AI libs. All other apps call `ai_engine.services.ai_service`.

---

## ⚛️ React Frontend — Feature-Sliced Design

```
frontend/src/
├── main.jsx                          # ReactDOM.createRoot
├── App.jsx                           # Providers + RouterOutlet
│
├── api/                              # Axios clients (one per resource)
│   ├── client.js                     # Base axios instance + interceptors
│   ├── auth.api.js
│   ├── students.api.js
│   ├── recruiters.api.js
│   ├── jobs.api.js
│   ├── applications.api.js
│   └── resumes.api.js
│
├── context/                          # React contexts
│   ├── AuthContext.jsx
│   └── ToastContext.jsx
│
├── hooks/                            # Reusable hooks
│   ├── useAuth.js
│   ├── useApi.js
│   └── useDebounce.js
│
├── layouts/
│   ├── PublicLayout.jsx
│   ├── StudentLayout.jsx
│   ├── RecruiterLayout.jsx
│   └── AdminLayout.jsx
│
├── routes/
│   ├── AppRoutes.jsx                 # central <Routes>
│   ├── ProtectedRoute.jsx
│   └── RoleRoute.jsx
│
├── components/                       # Shared UI atoms/molecules
│   ├── ui/                           # Button, Input, Card, Modal
│   ├── forms/
│   └── feedback/                     # Spinner, Toast, EmptyState
│
├── features/                         # Feature slices (smart)
│   ├── auth/
│   │   ├── components/
│   │   ├── pages/
│   │   │   ├── LoginPage.jsx
│   │   │   ├── RegisterPage.jsx
│   │   │   └── ForgotPasswordPage.jsx
│   │   ├── hooks/
│   │   └── slice.js                  # Redux slice (if used)
│   │
│   ├── student/
│   │   ├── pages/
│   │   │   ├── DashboardPage.jsx
│   │   │   ├── ProfilePage.jsx
│   │   │   ├── ResumeUploadPage.jsx
│   │   │   ├── JobsPage.jsx
│   │   │   ├── JobDetailPage.jsx
│   │   │   ├── ApplicationsPage.jsx
│   │   │   └── RecommendationsPage.jsx
│   │   ├── components/
│   │   └── hooks/
│   │
│   ├── recruiter/
│   │   ├── pages/
│   │   │   ├── DashboardPage.jsx
│   │   │   ├── PostJobPage.jsx
│   │   │   ├── ManageJobsPage.jsx
│   │   │   ├── ApplicationsPipelinePage.jsx
│   │   │   ├── CandidateDetailPage.jsx
│   │   │   └── AnalyticsPage.jsx
│   │   ├── components/
│   │   └── hooks/
│   │
│   └── admin/
│       ├── pages/
│       │   ├── DashboardPage.jsx
│       │   ├── UsersPage.jsx
│       │   ├── CompaniesPage.jsx
│       │   ├── ModerationPage.jsx
│       │   ├── AuditLogsPage.jsx
│       │   └── SystemSettingsPage.jsx
│       ├── components/
│       └── hooks/
│
├── store/                            # Optional Redux Toolkit
│   ├── index.js
│   └── slices/
│
├── styles/
│   ├── theme.scss
│   └── variables.scss
│
└── utils/
    ├── constants.js
    ├── formatters.js
    ├── validators.js
    └── tokenStorage.js
```

### Frontend Architectural Rules

1. **No business logic in pages** — pages call hooks; hooks call api/.
2. **One axios instance** with interceptors handles auth + refresh.
3. **Role-based routes** — `<RoleRoute role="STUDENT">` wraps each portal tree.
4. **Code-splitting** — every feature page is `React.lazy` loaded.
5. **CSS** — Bootstrap utility classes + SCSS module overrides; no inline styles.

---

⏭️ **Next:** [03 — Database Design](./03-database-design.md)
