# ADR-0002 — Use pgvector for Embeddings (vs Dedicated Vector DB)

## Status
Accepted — 2026-06-05

## Context
We need to store and search 384-dim embeddings for resumes and jobs. Options considered:
1. **pgvector** (PostgreSQL extension)
2. Pinecone / Weaviate (managed vector DB)
3. Qdrant (self-hosted)
4. OpenSearch k-NN

## Decision
We adopt **pgvector** with HNSW indexing.

## Rationale
| Criterion           | pgvector | Pinecone | Qdrant | OpenSearch |
| ------------------- | -------- | -------- | ------ | ---------- |
| Operational simplicity | ✅ One DB | ❌ Extra service | ❌ Extra service | ❌ Extra service |
| Transactional joins | ✅ Same tx | ❌ Async sync | ❌ Async sync | ❌ Async sync |
| Cost                | ✅ Free  | ❌ $$$    | ✅ Free | ✅ Free      |
| Scale (≤ 10M vectors) | ✅      | ✅        | ✅      | ✅          |
| Vendor lock-in      | ✅ None  | ❌ Yes    | ✅ None | ✅ None      |

At our projected scale (≤ 5M resumes in year-1) HNSW on pgvector comfortably hits < 50ms p95 nearest-neighbour queries.

## Consequences
- **Pros:** Single source of truth, transactional consistency, lower ops cost.
- **Cons:** If we exceed ~50M vectors, we will need to revisit (likely Qdrant).
- Migration path documented: dual-write + reindex into Qdrant if needed.
