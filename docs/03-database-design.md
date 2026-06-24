# 03 — Database Design

> PostgreSQL 15 with the **pgvector** extension for embedding similarity search.

## 🧬 Logical Entity Relationship Diagram

```mermaid
erDiagram
    USER ||--o| STUDENT_PROFILE : "1:1"
    USER ||--o| RECRUITER_PROFILE : "1:1"
    USER ||--o{ NOTIFICATION : "receives"
    USER ||--o{ AUDIT_LOG : "actor"

    COMPANY ||--o{ RECRUITER_PROFILE : "employs"
    COMPANY ||--o{ JOB : "posts"

    STUDENT_PROFILE ||--o{ EDUCATION : "has"
    STUDENT_PROFILE ||--o{ EXPERIENCE : "has"
    STUDENT_PROFILE ||--o{ PROJECT : "has"
    STUDENT_PROFILE ||--o{ CERTIFICATION : "has"
    STUDENT_PROFILE }o--o{ SKILL : "STUDENT_SKILL"
    STUDENT_PROFILE ||--o{ RESUME : "uploads"
    STUDENT_PROFILE ||--o{ APPLICATION : "applies"

    RESUME ||--|| PARSED_RESUME : "parses_to"
    RESUME ||--|| RESUME_EMBEDDING : "embedded_as"

    JOB }o--o{ SKILL : "JOB_SKILL_REQUIREMENT"
    JOB ||--|| JOB_EMBEDDING : "embedded_as"
    JOB ||--o{ APPLICATION : "receives"

    APPLICATION ||--o{ APPLICATION_STATUS_HISTORY : "transitions"
    APPLICATION ||--o{ INTERVIEW_SCHEDULE : "interviews"
    APPLICATION ||--|| MATCH_SCORE : "scored_by"
```

## 🏛️ Schema by Module

### Schema Diagram (Tabular)

| Table                          | Purpose                                          |
| ------------------------------ | ------------------------------------------------ |
| `users`                        | Auth root + role discriminator                   |
| `user_profiles`                | Generic profile (phone, avatar, dob)             |
| `student_profiles`             | Student-specific fields                          |
| `educations`                   | Degree, institution, GPA                         |
| `experiences`                  | Work / internship history                        |
| `projects`                     | Portfolio projects                               |
| `certifications`               | Certificates earned                              |
| `skills`                       | Skill master taxonomy                            |
| `student_skills`               | M2M with proficiency                             |
| `companies`                    | Company master                                   |
| `recruiter_profiles`           | Recruiter-specific fields                        |
| `jobs`                         | Job postings                                     |
| `job_skill_requirements`       | M2M with weight                                  |
| `resumes`                      | Uploaded resume files (versioned)                |
| `parsed_resumes`               | Structured JSON extracted from resume            |
| `resume_embeddings`            | `vector(384)`                                    |
| `job_embeddings`               | `vector(384)`                                    |
| `applications`                 | Student↔Job relationship                         |
| `application_status_history`   | FSM audit                                        |
| `interview_schedules`          | Interview rounds                                 |
| `match_scores`                 | AI-computed scores with breakdown                |
| `notifications`                | Per-user notifications                           |
| `notification_preferences`     | Channel opt-in/out                               |
| `audit_logs`                   | Admin-visible action trail                       |
| `platform_settings`            | Key/value config                                 |

---

## 🔑 Key DDL (PostgreSQL)

```sql
-- ──────────────────────────────────────────────────────────────
-- Extensions
-- ──────────────────────────────────────────────────────────────
CREATE EXTENSION IF NOT EXISTS pgcrypto;     -- gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS citext;       -- case-insensitive email
CREATE EXTENSION IF NOT EXISTS pg_trgm;      -- fuzzy text search
CREATE EXTENSION IF NOT EXISTS vector;       -- pgvector for embeddings

-- ──────────────────────────────────────────────────────────────
-- USERS
-- ──────────────────────────────────────────────────────────────
CREATE TYPE user_role AS ENUM ('STUDENT', 'RECRUITER', 'ADMIN');

CREATE TABLE users (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    email           CITEXT      UNIQUE NOT NULL,
    password        TEXT        NOT NULL,            -- Argon2 hash
    role            user_role   NOT NULL,
    is_active       BOOLEAN     NOT NULL DEFAULT TRUE,
    is_verified     BOOLEAN     NOT NULL DEFAULT FALSE,
    last_login_at   TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_users_role ON users(role) WHERE is_active = TRUE;

-- ──────────────────────────────────────────────────────────────
-- COMPANIES
-- ──────────────────────────────────────────────────────────────
CREATE TABLE companies (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(255) NOT NULL,
    slug            VARCHAR(255) UNIQUE NOT NULL,
    website         VARCHAR(500),
    industry        VARCHAR(100),
    size            VARCHAR(50),                     -- "1-10", "11-50", ...
    headquarters    VARCHAR(255),
    description     TEXT,
    logo_url        TEXT,
    is_verified     BOOLEAN     NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ──────────────────────────────────────────────────────────────
-- STUDENT / RECRUITER PROFILES
-- ──────────────────────────────────────────────────────────────
CREATE TABLE student_profiles (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID        UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    first_name      VARCHAR(100) NOT NULL,
    last_name       VARCHAR(100) NOT NULL,
    headline        VARCHAR(255),
    summary         TEXT,
    phone           VARCHAR(20),
    location        VARCHAR(255),
    linkedin_url    VARCHAR(500),
    github_url      VARCHAR(500),
    portfolio_url   VARCHAR(500),
    avatar_url      TEXT,
    years_experience NUMERIC(4,1) DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE recruiter_profiles (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID        UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    company_id      UUID        NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
    first_name      VARCHAR(100) NOT NULL,
    last_name       VARCHAR(100) NOT NULL,
    designation     VARCHAR(150),
    phone           VARCHAR(20),
    avatar_url      TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ──────────────────────────────────────────────────────────────
-- EDUCATION / EXPERIENCE / PROJECTS / CERTIFICATIONS
-- ──────────────────────────────────────────────────────────────
CREATE TABLE educations (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id      UUID        NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
    institution     VARCHAR(255) NOT NULL,
    degree          VARCHAR(150) NOT NULL,
    field_of_study  VARCHAR(150),
    grade           VARCHAR(50),
    start_date      DATE,
    end_date        DATE,
    is_current      BOOLEAN     DEFAULT FALSE,
    description     TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE experiences (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id      UUID        NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
    company_name    VARCHAR(255) NOT NULL,
    title           VARCHAR(150) NOT NULL,
    employment_type VARCHAR(50),
    location        VARCHAR(255),
    start_date      DATE        NOT NULL,
    end_date        DATE,
    is_current      BOOLEAN     DEFAULT FALSE,
    description     TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE projects (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id      UUID        NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
    title           VARCHAR(255) NOT NULL,
    description     TEXT,
    tech_stack      TEXT[],
    url             VARCHAR(500),
    start_date      DATE,
    end_date        DATE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE certifications (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id      UUID        NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
    name            VARCHAR(255) NOT NULL,
    issuer          VARCHAR(255),
    issued_on       DATE,
    expires_on      DATE,
    credential_url  VARCHAR(500),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ──────────────────────────────────────────────────────────────
-- SKILLS TAXONOMY
-- ──────────────────────────────────────────────────────────────
CREATE TABLE skills (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    name            CITEXT      UNIQUE NOT NULL,
    category        VARCHAR(100),                    -- "Language", "Framework", ...
    aliases         TEXT[]      DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_skills_name_trgm ON skills USING gin (name gin_trgm_ops);

CREATE TYPE proficiency AS ENUM ('BEGINNER','INTERMEDIATE','ADVANCED','EXPERT');

CREATE TABLE student_skills (
    student_id      UUID        NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
    skill_id        UUID        NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    proficiency     proficiency NOT NULL DEFAULT 'INTERMEDIATE',
    years           NUMERIC(4,1),
    PRIMARY KEY (student_id, skill_id)
);

-- ──────────────────────────────────────────────────────────────
-- RESUMES
-- ──────────────────────────────────────────────────────────────
CREATE TYPE resume_status AS ENUM ('UPLOADED','PARSING','PARSED','FAILED');

CREATE TABLE resumes (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id      UUID        NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
    file_url        TEXT        NOT NULL,            -- S3 key
    file_name       VARCHAR(255) NOT NULL,
    mime_type       VARCHAR(100) NOT NULL,
    size_bytes      BIGINT      NOT NULL,
    version         INT         NOT NULL DEFAULT 1,
    is_primary      BOOLEAN     NOT NULL DEFAULT FALSE,
    status          resume_status NOT NULL DEFAULT 'UPLOADED',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_resumes_student_primary ON resumes(student_id) WHERE is_primary = TRUE;

CREATE TABLE parsed_resumes (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    resume_id       UUID        UNIQUE NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,
    raw_text        TEXT        NOT NULL,
    sections        JSONB       NOT NULL DEFAULT '{}'::jsonb,   -- {summary, edu, exp, skills, ...}
    extracted_skills TEXT[]     DEFAULT '{}',
    parsed_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_parsed_sections_gin ON parsed_resumes USING gin (sections);

CREATE TABLE resume_embeddings (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    resume_id       UUID        UNIQUE NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,
    model_name      VARCHAR(100) NOT NULL,           -- "all-MiniLM-L6-v2"
    embedding       vector(384) NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- HNSW index for fast approximate-NN search
CREATE INDEX idx_resume_embedding_hnsw
  ON resume_embeddings USING hnsw (embedding vector_cosine_ops);

-- ──────────────────────────────────────────────────────────────
-- JOBS
-- ──────────────────────────────────────────────────────────────
CREATE TYPE job_status   AS ENUM ('DRAFT','PUBLISHED','PAUSED','CLOSED','ARCHIVED');
CREATE TYPE job_type     AS ENUM ('FULL_TIME','PART_TIME','INTERNSHIP','CONTRACT');
CREATE TYPE work_mode    AS ENUM ('ONSITE','REMOTE','HYBRID');

CREATE TABLE jobs (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id      UUID        NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    posted_by       UUID        NOT NULL REFERENCES recruiter_profiles(id) ON DELETE RESTRICT,
    title           VARCHAR(255) NOT NULL,
    description     TEXT        NOT NULL,
    responsibilities TEXT,
    requirements    TEXT,
    location        VARCHAR(255),
    work_mode       work_mode   NOT NULL DEFAULT 'ONSITE',
    job_type        job_type    NOT NULL DEFAULT 'FULL_TIME',
    experience_min  NUMERIC(4,1) DEFAULT 0,
    experience_max  NUMERIC(4,1),
    salary_min      NUMERIC(12,2),
    salary_max      NUMERIC(12,2),
    currency        CHAR(3)     DEFAULT 'USD',
    status          job_status  NOT NULL DEFAULT 'DRAFT',
    published_at    TIMESTAMPTZ,
    closes_at       TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_jobs_status_published ON jobs(status, published_at DESC) WHERE status = 'PUBLISHED';
CREATE INDEX idx_jobs_title_trgm ON jobs USING gin (title gin_trgm_ops);

CREATE TABLE job_skill_requirements (
    job_id          UUID        NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    skill_id        UUID        NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    weight          NUMERIC(3,2) NOT NULL DEFAULT 1.0,    -- 0.0 - 1.0
    is_required     BOOLEAN     NOT NULL DEFAULT TRUE,
    PRIMARY KEY (job_id, skill_id)
);

CREATE TABLE job_embeddings (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id          UUID        UNIQUE NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    model_name      VARCHAR(100) NOT NULL,
    embedding       vector(384) NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_job_embedding_hnsw
  ON job_embeddings USING hnsw (embedding vector_cosine_ops);

-- ──────────────────────────────────────────────────────────────
-- APPLICATIONS
-- ──────────────────────────────────────────────────────────────
CREATE TYPE application_status AS ENUM
  ('APPLIED','SCREENING','SHORTLISTED','INTERVIEW','OFFER','HIRED','REJECTED','WITHDRAWN');

CREATE TABLE applications (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id      UUID        NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
    job_id          UUID        NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    resume_id       UUID        NOT NULL REFERENCES resumes(id) ON DELETE RESTRICT,
    cover_letter    TEXT,
    status          application_status NOT NULL DEFAULT 'APPLIED',
    score           NUMERIC(5,4),                    -- 0.0000 – 1.0000
    score_breakdown JSONB,
    applied_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(student_id, job_id)
);
CREATE INDEX idx_apps_job_status_score ON applications(job_id, status, score DESC);
CREATE INDEX idx_apps_student ON applications(student_id, applied_at DESC);

CREATE TABLE application_status_history (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    application_id  UUID        NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    from_status     application_status,
    to_status       application_status NOT NULL,
    changed_by      UUID        REFERENCES users(id) ON DELETE SET NULL,
    note            TEXT,
    changed_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE interview_schedules (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    application_id  UUID        NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    round_name      VARCHAR(100),
    scheduled_at    TIMESTAMPTZ NOT NULL,
    duration_minutes INT        NOT NULL DEFAULT 60,
    mode            VARCHAR(50),                     -- "VIDEO", "ONSITE", "PHONE"
    meeting_link    TEXT,
    interviewer_ids UUID[],
    notes           TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ──────────────────────────────────────────────────────────────
-- MATCH SCORES
-- ──────────────────────────────────────────────────────────────
CREATE TABLE match_scores (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id      UUID        NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
    job_id          UUID        NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    score           NUMERIC(5,4) NOT NULL,
    breakdown       JSONB       NOT NULL,
    model_version   VARCHAR(50) NOT NULL,
    computed_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(student_id, job_id, model_version)
);
CREATE INDEX idx_match_job_score ON match_scores(job_id, score DESC);

-- ──────────────────────────────────────────────────────────────
-- NOTIFICATIONS
-- ──────────────────────────────────────────────────────────────
CREATE TABLE notifications (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID        NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type            VARCHAR(100) NOT NULL,
    title           VARCHAR(255) NOT NULL,
    body            TEXT,
    payload         JSONB,
    read_at         TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_notifications_user_unread
  ON notifications(user_id, created_at DESC) WHERE read_at IS NULL;

-- ──────────────────────────────────────────────────────────────
-- AUDIT LOGS
-- ──────────────────────────────────────────────────────────────
CREATE TABLE audit_logs (
    id              BIGSERIAL   PRIMARY KEY,
    actor_id        UUID        REFERENCES users(id) ON DELETE SET NULL,
    action          VARCHAR(100) NOT NULL,
    entity_type     VARCHAR(100) NOT NULL,
    entity_id       UUID,
    metadata        JSONB,
    ip_address      INET,
    user_agent      TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_audit_actor ON audit_logs(actor_id, created_at DESC);
CREATE INDEX idx_audit_entity ON audit_logs(entity_type, entity_id);
```

## 🧠 Vector Search Query Example

```sql
-- Top-20 candidate resumes for a given job
SELECT  s.id,
        s.first_name, s.last_name,
        1 - (re.embedding <=> je.embedding) AS similarity
FROM    resume_embeddings re
JOIN    resumes r          ON r.id = re.resume_id AND r.is_primary
JOIN    student_profiles s ON s.id = r.student_id
JOIN    job_embeddings  je ON je.job_id = $1
ORDER BY re.embedding <=> je.embedding ASC          -- cosine distance
LIMIT 20;
```

## 🛡️ Data-Integrity Rules

| Rule                                  | Enforcement                                   |
| ------------------------------------- | --------------------------------------------- |
| Email uniqueness                      | `UNIQUE` + `CITEXT`                           |
| Only one primary resume per student   | Partial unique index + service-level check    |
| Application uniqueness per (student,job) | `UNIQUE(student_id, job_id)`               |
| Cascade on user delete                | `ON DELETE CASCADE` (GDPR right-to-erasure)   |
| FSM transitions                       | Service layer rejects invalid status changes  |
| Timestamps                            | `created_at/updated_at` via Django mixin      |

## 📈 Indexing Strategy

1. **B-tree** on FKs + frequently filtered columns (`status`, `published_at`)
2. **GIN trigram** for fuzzy LIKE on `title`, `skill name`
3. **HNSW (pgvector)** for embedding cosine similarity
4. **Partial indexes** for sparse boolean filters (e.g. unread notifications)
5. **JSONB GIN** for `sections` and `score_breakdown` ad-hoc queries

## 🔄 Migration Discipline

- Generated via `makemigrations` — committed atomically with code.
- **No data loss migrations** — destructive changes go through `Add column → Backfill task → Switch reads → Drop old column` over multiple deploys.
- Production migrations gated by `--plan` review in CI.

---

⏭️ **Next:** [04 — API Architecture](./04-api-architecture.md)
