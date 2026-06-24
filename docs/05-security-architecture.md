# 05 — Security Architecture

> Defence-in-depth aligned with **OWASP Top-10 (2021)**, **OWASP ASVS L2**, and **GDPR** requirements.

## 🛡️ Security Layers

```
┌─────────────────────────────────────────────────────────┐
│ L1 — Edge: WAF, DDoS, TLS 1.3, HSTS                     │
├─────────────────────────────────────────────────────────┤
│ L2 — Network: Private subnets, Security Groups, mTLS    │
├─────────────────────────────────────────────────────────┤
│ L3 — Application: AuthN/Z, CSRF, CORS, Input validation │
├─────────────────────────────────────────────────────────┤
│ L4 — Data: Encryption at rest & in transit, field-level │
├─────────────────────────────────────────────────────────┤
│ L5 — Operational: Audit, monitoring, key rotation       │
└─────────────────────────────────────────────────────────┘
```

## 🔐 Authentication

- **JWT (SimpleJWT)** with HS256 signing (HS512 in prod) — secret rotated quarterly via AWS Secrets Manager.
- **Password hashing:** Argon2id (`PASSWORD_HASHERS` first entry) with PBKDF2 fallback.
- **Password policy:** min 12 chars, 1 upper, 1 digit, 1 symbol; checked against `zxcvbn` strength score ≥ 3 and HaveIBeenPwned k-anonymity API.
- **Email verification mandatory** before privileged actions (job posting, application).
- **MFA (TOTP)** — optional for Students, **mandatory** for Recruiters & Admins.
- **Account lockout:** 5 failed attempts in 15 min → 30-min cooldown + alert email.
- **Session control:** refresh-token rotation + reuse detection → invalidate entire family.

## 🪪 Authorization (RBAC + Object-Level)

### Roles
```python
class UserRole(TextChoices):
    STUDENT   = "STUDENT"
    RECRUITER = "RECRUITER"
    ADMIN     = "ADMIN"
```

### DRF Permission Matrix

| Resource           | STUDENT          | RECRUITER             | ADMIN           |
| ------------------ | ---------------- | --------------------- | --------------- |
| Own Student Profile| RW               | R (if applied)        | RW              |
| Other Student      | —                | R (limited)           | RW              |
| Own Resume         | RW               | R (if applied)        | R               |
| Job (own company)  | R (published)    | RW                    | RW              |
| Job (any)          | R (published)    | R                     | RW              |
| Application (own)  | RW               | —                     | R               |
| Application (job)  | —                | RW (own jobs)         | RW              |
| Admin endpoints    | ✖                | ✖                     | ✔               |

### Object-Level Permission Example
```python
class IsRecruiterOfJob(BasePermission):
    def has_object_permission(self, request, view, obj: Job) -> bool:
        return (
            request.user.role == UserRole.RECRUITER
            and obj.company_id == request.user.recruiter_profile.company_id
        )
```

## 🚫 OWASP Top-10 Mitigations

| OWASP                  | Mitigation                                                                    |
| ---------------------- | ----------------------------------------------------------------------------- |
| A01 Broken Access Ctrl | Object-level perms, RBAC tests, `django-guardian` for fine-grained            |
| A02 Cryptographic Fail | TLS 1.3 only, Argon2id, AES-GCM at rest, Fernet field encryption for PII      |
| A03 Injection          | ORM-only (no raw SQL), parameterised queries, DRF serializer validation        |
| A04 Insecure Design    | Threat modelling per feature (STRIDE)                                         |
| A05 Misconfiguration   | `DEBUG=False`, security headers, hardened Dockerfile, no default creds        |
| A06 Vulnerable Deps    | Dependabot, `pip-audit`, `npm audit`, monthly base-image rebuild              |
| A07 ID & Auth Failure  | MFA, lockout, password policy, JWT rotation                                   |
| A08 Software Integrity | Signed Docker images, GitHub Actions OIDC, SBOM (CycloneDX)                   |
| A09 Logging Failure    | Structured JSON logs to CloudWatch, no PII in logs                            |
| A10 SSRF               | Allow-list for outbound URLs (LinkedIn/Github fetch), no user-supplied URLs to internal ranges |

## 🌐 HTTP Security Headers (Nginx)

```nginx
add_header Strict-Transport-Security  "max-age=63072000; includeSubDomains; preload" always;
add_header X-Content-Type-Options     "nosniff" always;
add_header X-Frame-Options            "DENY" always;
add_header Referrer-Policy            "strict-origin-when-cross-origin" always;
add_header Permissions-Policy         "geolocation=(), camera=(), microphone=()" always;
add_header Content-Security-Policy    "default-src 'self'; img-src 'self' data: https:; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self' https://api.smarthire.ai; frame-ancestors 'none';" always;
add_header Cross-Origin-Opener-Policy "same-origin" always;
add_header Cross-Origin-Resource-Policy "same-site" always;
```

## 🍪 CORS & CSRF

- **CORS** via `django-cors-headers`:
  - `CORS_ALLOWED_ORIGINS=["https://app.smarthire.ai"]`
  - No wildcard in production
- **CSRF**: enforced on session-cookie endpoints (Django Admin). API uses JWT in `Authorization` header → CSRF not required, but state-changing endpoints accept only `application/json`.

## 🔑 Secrets Management

| Environment | Store                             |
| ----------- | --------------------------------- |
| Local dev   | `.env` (git-ignored)              |
| Staging/Prod| **AWS Secrets Manager** + IRSA    |
| CI          | GitHub Actions OIDC → AWS roles   |

- Application reads secrets at boot via `boto3` and caches in process memory.
- **Rotation:** Postgres + JWT signing key + Gemini API key on 90-day schedule.

## 🗃️ Data Protection

### At Rest
- **RDS Postgres:** AES-256 (KMS-managed)
- **S3 buckets:** SSE-KMS + bucket policies denying unencrypted PUTs
- **Backups:** encrypted snapshots, 30-day retention, cross-region replication

### In Transit
- TLS 1.3 (ALB → CloudFront → client)
- TLS 1.2+ internal (Postgres `sslmode=verify-full`)
- Redis with `rediss://` and ACL passwords

### Field-Level (PII)
Sensitive fields encrypted via `django-fernet-fields`:
```python
class StudentProfile(models.Model):
    phone = EncryptedCharField(max_length=20, null=True)
    dob   = EncryptedDateField(null=True)
```

## 🧾 GDPR & Privacy

| Right             | Implementation                                                  |
| ----------------- | --------------------------------------------------------------- |
| Access            | `GET /auth/me/export/` → ZIP of all user data                   |
| Erasure           | `DELETE /auth/me/` → soft-delete + 30-day purge job             |
| Portability       | JSON export                                                     |
| Rectification     | All profile fields are PATCH-able                               |
| Consent log       | `audit_logs` with `consent_given_at`                            |
| Data minimisation | DOB / phone optional; resume PDFs purged on account deletion    |
| DPO contact       | `dpo@smarthire.ai` referenced in privacy policy                 |

## 🔍 File Upload Hardening (Resumes)

1. **Whitelist MIME:** `application/pdf`, `application/msword`, `application/vnd.openxmlformats-officedocument.wordprocessingml.document`
2. **Magic-byte validation** with `python-magic` (don't trust extension or header)
3. **Size limit:** 5 MB (Nginx `client_max_body_size`)
4. **AV scan:** ClamAV sidecar before persisting to S3 (Celery task)
5. **Sandboxed parsing:** `pdfminer.six` in worker process with `seccomp` profile
6. **Pre-signed URL** download (no public S3)
7. **Filename normalisation** — UUID rename, original kept in DB

## 🚨 Rate Limiting & Bot Protection

| Layer    | Tool                       | Scope                  |
| -------- | -------------------------- | ---------------------- |
| Edge     | AWS WAF + Bot Control      | Geo / IP reputation    |
| Nginx    | `limit_req_zone`           | Burst protection       |
| DRF      | Throttle classes           | Per endpoint / user    |
| App      | django-axes                | Login brute-force      |

## 📋 Audit Logging

Every privileged action emits:
```json
{
  "actor_id": "uuid",
  "action": "APPLICATION.STATUS_CHANGED",
  "entity_type": "application",
  "entity_id": "uuid",
  "metadata": {"from": "APPLIED", "to": "SHORTLISTED"},
  "ip_address": "203.0.113.42",
  "user_agent": "...",
  "request_id": "uuid",
  "created_at": "2026-06-05T10:33:21Z"
}
```

Logs are write-only from app — admin can read via `/admin/audit-logs/` (paginated, filterable).

## 🤖 AI-Specific Security

- **Prompt-injection defence:** All user content wrapped in delimiters; system prompt forbids overriding rules; output validated against JSON schema.
- **PII redaction** before sending to Gemini: phone, email, address scrubbed via regex + spaCy NER replacement with `<EMAIL>` etc.
- **Output filtering:** Gemini responses scanned for leaked system prompt fragments.
- **Rate limits & budgets** per user to prevent abuse (token quota).
- **Model versioning:** Pinned model + version recorded in `match_scores.model_version` for reproducibility.

## 🧪 Security Testing in CI

| Check               | Tool                                   |
| ------------------- | -------------------------------------- |
| SAST (Python)       | `bandit`                               |
| SAST (JS)           | `eslint-plugin-security`               |
| Dependency scan     | `pip-audit`, `npm audit`, Snyk         |
| Secret scanning     | `gitleaks` pre-commit + GH Advanced    |
| Container scan      | `trivy` on every image                 |
| IaC scan            | `checkov` on Terraform & K8s manifests |
| DAST (nightly)      | OWASP ZAP baseline against staging     |
| Pen-test            | Quarterly external                     |

## 🚑 Incident Response

1. **Detect** — CloudWatch alarms / Sentry / WAF triggers PagerDuty
2. **Triage** — Severity 1-4 matrix in runbook
3. **Contain** — Rotate keys, revoke tokens, scale down compromised pods
4. **Eradicate** — Patch, redeploy, force-logout users if needed
5. **Recover** — Restore from snapshot if integrity affected
6. **Post-mortem** — Blameless RCA within 5 business days

---

⏭️ **Next:** [06 — AI Architecture](./06-ai-architecture.md)
