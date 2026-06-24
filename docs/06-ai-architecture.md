# 06 — AI Architecture

> The intelligence layer of SmartHire AI. Combines **Gemini** (LLM reasoning), **spaCy** (deterministic NLP), and **Sentence Transformers** (semantic embeddings) behind a single internal service façade.

## 🧠 Capabilities

| Capability                       | Engine                          |
| -------------------------------- | ------------------------------- |
| Resume text extraction           | `pdfminer.six`, `python-docx`   |
| Skill / entity extraction        | **spaCy** (en_core_web_lg + custom NER) |
| Resume → vector embedding        | **Sentence Transformers** (`all-MiniLM-L6-v2`) |
| Job → vector embedding           | Same model (shared space)       |
| Semantic Resume ↔ Job matching   | pgvector cosine similarity      |
| Final composite scoring          | Hybrid (semantic + rules)       |
| Resume feedback / improvement    | **Gemini 1.5 Pro**              |
| Job-description generation       | **Gemini 1.5 Pro**              |
| Interview question generation    | **Gemini 1.5 Pro**              |
| Skill suggestions / normalisation| Gemini + skills taxonomy lookup |

## 🏛️ Logical Diagram

```
┌──────────────────────────────────────────────────────────────────┐
│                     APPLICATION LAYER (Django)                    │
│                                                                  │
│            ai_engine.services.ai_service (facade)                │
└────────┬────────────────────┬────────────────────────┬──────────┘
         │ enqueue           │ enqueue                │ sync (LLM)
         ▼                    ▼                        ▼
┌──────────────────────────────────────────────────────────────────┐
│                       CELERY WORKERS                              │
│  ┌─────────────────────┐ ┌──────────────────────┐                │
│  │ resume_pipeline     │ │ matching_pipeline    │                │
│  │  • extract_text     │ │  • fetch embeddings  │                │
│  │  • spaCy NER        │ │  • compute scores    │                │
│  │  • embed (ST)       │ │  • persist           │                │
│  │  • upsert pgvector  │ └──────────────────────┘                │
│  └─────────────────────┘                                         │
└────────┬──────────────────────────┬──────────────────────────────┘
         │ vectors                  │ LLM call
         ▼                          ▼
┌──────────────────────┐   ┌──────────────────────────────────────┐
│ POSTGRES + pgvector  │   │ GEMINI API (Vertex AI / Google AI)   │
│  HNSW cosine index   │   │  Generative reasoning                │
└──────────────────────┘   └──────────────────────────────────────┘
```

## 🔄 Resume Ingestion Pipeline

```
[Upload] → S3
   │
   ▼
[Celery: parse_resume]
   ├─ download from S3
   ├─ detect MIME, run AV scan
   ├─ extract text (pdfminer / docx)
   ├─ section detection (regex + LLM fallback)
   ├─ spaCy NER → skills, education, dates
   ├─ normalise skills → SKILLS taxonomy ids
   ├─ persist ParsedResume(sections, extracted_skills)
   └─ enqueue → embed_resume
        │
        ▼
[Celery: embed_resume]
   ├─ build embedding text (summary + skills + last 3 experiences)
   ├─ SentenceTransformer.encode()
   ├─ upsert ResumeEmbedding(vector(384), model_name="all-MiniLM-L6-v2")
   └─ enqueue → rematch_student (asynchronously refresh top jobs)
```

## 🔄 Job Ingestion Pipeline

```
[Recruiter POST /jobs] (or PATCH)
   │
   ▼
[on_commit signal] → enqueue embed_job
   │
   ▼
[Celery: embed_job]
   ├─ compose: title + description + requirements + skills
   ├─ SentenceTransformer.encode()
   ├─ upsert JobEmbedding
   └─ enqueue rematch_job  (rank top-K candidates and cache)
```

## 🧮 Matching Pipeline (Composite Scoring)

```
score = w_sem * semantic_similarity      (cosine, pgvector)
      + w_skl * skill_overlap            (weighted Jaccard on skills)
      + w_exp * experience_match         (clipped years vs min/max)
      + w_edu * education_match          (degree-rank ladder)
      + w_loc * location_match           (city/remote rules)

Default weights (tunable per company):
  w_sem=0.45  w_skl=0.30  w_exp=0.15  w_edu=0.05  w_loc=0.05
```

### Implementation Sketch
```python
class HybridMatchScorer:
    weights = {"sem":0.45,"skl":0.30,"exp":0.15,"edu":0.05,"loc":0.05}

    def score(self, student: Student, job: Job) -> MatchBreakdown:
        sem = self._semantic(student, job)               # 0..1
        skl = self._skill_overlap(student, job)          # 0..1
        exp = self._experience_match(student, job)       # 0..1
        edu = self._education_match(student, job)        # 0..1
        loc = self._location_match(student, job)         # 0..1
        final = sum(v*self.weights[k] for k,v in
                    dict(sem=sem,skl=skl,exp=exp,edu=edu,loc=loc).items())
        return MatchBreakdown(sem,skl,exp,edu,loc, final)
```

### Top-K Query (recruiter side)
```sql
WITH job_vec AS (SELECT embedding FROM job_embeddings WHERE job_id = %s)
SELECT  s.id, s.first_name, s.last_name,
        1 - (re.embedding <=> jv.embedding) AS sem_sim
FROM    resume_embeddings re
JOIN    resumes r          ON r.id = re.resume_id AND r.is_primary
JOIN    student_profiles s ON s.id = r.student_id
CROSS JOIN job_vec jv
ORDER BY re.embedding <=> jv.embedding ASC
LIMIT 50;
```
The 50 candidates are re-ranked through the composite scorer to produce the final list.

## 🪄 LLM (Gemini) Use-Cases

### 1. Resume Feedback
**Inputs:** parsed resume sections (PII redacted) + target role  
**Prompt template:** [`backend/apps/ai_engine/prompts/resume_feedback.md`](../backend/apps/ai_engine/prompts/resume_feedback.md)

**Output JSON schema:**
```json
{
  "overall_score": 0-100,
  "strengths": ["string"],
  "weaknesses": ["string"],
  "section_feedback": {
    "summary": "string",
    "experience": "string",
    "skills": "string",
    "projects": "string",
    "education": "string"
  },
  "suggested_keywords": ["string"],
  "ats_compatibility": 0-100
}
```

### 2. Job Description Generation
- Recruiter provides title + key responsibilities → Gemini drafts polished JD
- Validated against bias-language linter before saving

### 3. Interview Question Generation
- Given JD + candidate resume → 10 tailored questions (technical/behavioural/situational mix)

### 4. Skill Normalisation
- Free-text skills mapped to taxonomy ids via embedding nearest-neighbour + Gemini fallback for ambiguous

## 🧱 Internal Module Layout

```
backend/apps/ai_engine/
├── clients/
│   ├── gemini_client.py         # google-generativeai wrapper + retries + budget
│   ├── embedding_client.py      # SentenceTransformer singleton + batch encode
│   └── spacy_client.py          # spaCy pipeline (lazy load)
├── pipelines/
│   ├── resume_pipeline.py       # high-level orchestration
│   ├── job_pipeline.py
│   ├── matching_pipeline.py
│   └── feedback_pipeline.py
├── prompts/                     # versioned, reviewed prompts
│   ├── resume_feedback.md
│   ├── jd_generation.md
│   ├── jd_improvement.md
│   ├── interview_questions.md
│   └── skill_normalisation.md
├── services/
│   └── ai_service.py            # PUBLIC FAÇADE — other apps only import this
├── schemas/                     # Pydantic models for LLM I/O validation
│   ├── feedback.py
│   ├── jd.py
│   └── interview.py
├── exceptions.py                # AIServiceUnavailable, PromptInjectionDetected, ...
├── tasks.py                     # Celery entrypoints
└── tests/
```

## ⚙️ Configuration

```python
# config/settings/base.py
AI_ENGINE = {
    "EMBEDDING_MODEL":    "all-MiniLM-L6-v2",
    "EMBEDDING_DIM":      384,
    "EMBEDDING_BATCH":    32,
    "GEMINI_MODEL":       "gemini-1.5-pro",
    "GEMINI_TIMEOUT_S":   30,
    "GEMINI_MAX_RETRIES": 3,
    "GEMINI_TEMPERATURE": 0.2,
    "USER_TOKEN_QUOTA":   {"daily": 100_000},
    "MATCH_WEIGHTS":      {"sem":0.45,"skl":0.30,"exp":0.15,"edu":0.05,"loc":0.05},
    "MATCH_TOPK_CANDIDATES": 50,
    "PII_REDACTION_ENABLED": True,
}
```

## 🚦 Reliability Patterns

| Pattern              | Implementation                                         |
| -------------------- | ------------------------------------------------------ |
| Timeout              | 30s on Gemini, 5s on embedding inference               |
| Retry                | Exponential backoff (1, 2, 4s), 3 attempts             |
| Circuit Breaker      | `pybreaker` opens after 5 consecutive Gemini failures  |
| Bulkhead             | Dedicated Celery queue `ai_queue` (separate worker)    |
| Fallback             | If Gemini down → return cached feedback or graceful 503|
| Idempotency          | Task keys hash(input) — duplicate calls coalesced      |
| Caching              | Redis cache for (text_hash, model) → embedding (24h)   |

## 🧪 Evaluation & Quality

| Metric                  | Target            | Tool                          |
| ----------------------- | ----------------- | ----------------------------- |
| Embedding latency p95   | < 200 ms          | Prometheus histogram          |
| Gemini latency p95      | < 8 s             | Prometheus + alert            |
| Match NDCG@10           | ≥ 0.80            | Offline eval on labelled set  |
| Skill extraction F1     | ≥ 0.85            | Annotated gold set            |
| Hallucination rate      | < 2%              | Sampled human review          |
| Bias score (resume fb)  | < threshold       | Fairness suite (gender/ethnic)|

A weekly batch job exports samples for human review → feedback loop into prompt iteration.

## 🔁 Model & Prompt Versioning

- Prompts live in git → every change is a PR → CHANGELOG entry
- `model_version` (e.g., `"gemini-1.5-pro@2025-12"`) saved alongside every output
- A/B testing: two prompt versions can be served via feature flag (LaunchDarkly / Unleash)

## 💰 Cost Controls

- Per-user daily token quota → soft block + Gemini-free degraded mode
- Aggressive caching on idempotent prompts
- Embedding model runs locally (no per-call cost)
- Nightly cost report → Slack `#smarthire-ai-costs`

## 🛡️ AI Security (recap from §05)

- PII redaction before any LLM call
- Strict JSON schema parsing on output (rejects malformed)
- Prompt-injection detection: simple regex + LLM judge
- System prompt never echoed to user
- All AI inputs/outputs persisted with TTL (90 days) for audit

---

⏭️ **Next:** [07 — Deployment Architecture](./07-deployment-architecture.md)
