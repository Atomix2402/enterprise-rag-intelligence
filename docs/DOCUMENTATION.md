# Enterprise RAG Intelligence — Technical Documentation

**Version:** 1.0.0  
**Project:** Secure, multi-source Retrieval-Augmented Generation (RAG) for enterprise data silos with Role-Based Access Control (RBAC).

---

## Related documents

| Document | Use case |
|----------|----------|
| [EXECUTIVE_SUMMARY.md](./EXECUTIVE_SUMMARY.md) | One-page overview for stakeholders |
| [PROJECT_OUTLINE.md](./PROJECT_OUTLINE.md) | Formal PDF-style outline (Roman numerals) |
| [executive_summary.html](./executive_summary.html) | Eye-catching print/PDF export (browser) |

---

## Table of Contents

1. [Overview](#1-overview)
2. [Technology Stack](#2-technology-stack)
3. [System Architecture](#3-system-architecture)
4. [End-to-End Pipeline](#4-end-to-end-pipeline)
5. [Module Reference](#5-module-reference)
6. [Data Model](#6-data-model)
7. [Configuration](#7-configuration)
8. [Scripts and Deployment](#8-scripts-and-deployment)
9. [Security Model](#9-security-model)
10. [Evaluation](#10-evaluation)

---

## 1. Overview

### 1.1 Problem Statement

Large organizations store information across disconnected systems: PDFs, databases, JSON logs, compliance records, and operational datasets. Employees need natural-language access to this knowledge without exposing data they are not authorized to see.

### 1.2 Solution

This system implements a **production-style RAG pipeline** that:

- Ingests heterogeneous file formats into a unified chunk index
- Routes user questions to relevant data silos
- Retrieves context using **hybrid search** (semantic + keyword)
- Enforces **RBAC** before and after retrieval
- Generates **grounded answers** with citations and quality metrics

### 1.3 Design Principles

| Principle | Implementation |
|-----------|----------------|
| No model training | Pre-trained embedding and reranking models only |
| Grounded answers | Answers constrained to retrieved context |
| Defense in depth | RBAC at vector DB filter + application filter |
| Explainability | Citations, retrieval trace, confidence, faithfulness |
| Modularity | Separate packages for ingestion, indexing, retrieval, generation |

---

## 2. Technology Stack

### 2.1 Core Runtime

| Technology | Version (min) | Purpose |
|------------|---------------|---------|
| **Python** | 3.11+ | Application language |
| **Pydantic** | 2.9+ | Request/response schemas and settings validation |
| **pydantic-settings** | 2.6+ | Environment-based configuration (`.env`) |

### 2.2 Machine Learning and Retrieval

| Technology | Model / Component | Purpose |
|------------|-------------------|---------|
| **sentence-transformers** | `BAAI/bge-small-en-v1.5` | Dense vector embeddings for semantic search |
| **sentence-transformers (CrossEncoder)** | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Rerank retrieved chunks by query relevance |
| **ChromaDB** | Persistent local store | Vector database with metadata filtering |
| **rank-bm25** | BM25Okapi | Sparse lexical retrieval (keyword matching) |
| **NumPy / scikit-learn** | — | Supporting numerical operations |

### 2.3 Document and Data Processing

| Technology | Purpose |
|------------|---------|
| **PyPDF** | Extract text from PDF documents |
| **pandas** | Parse CSV/tabular enterprise data |
| **sqlite3** (stdlib) | Read SQLite database dumps |
| **json** (stdlib) | Parse JSON logs and audit trails |

### 2.4 API and Interface

| Technology | Purpose |
|------------|---------|
| **FastAPI** | REST API (`/query`, `/ingest`, `/health`) |
| **Uvicorn** | ASGI server for production deployment |
| **Typer + Rich** | Command-line interface with formatted output |

### 2.5 Optional Generation

| Technology | Purpose |
|------------|---------|
| **OpenAI API** (`gpt-4o-mini` default) | Natural-language answer synthesis from context |
| **Extractive fallback** | Returns retrieved text when no API key is set |

### 2.6 Deployment

| Technology | Purpose |
|------------|---------|
| **Docker** | Containerized API deployment |
| **docker-compose** | Single-command service startup with volume for Chroma |

### 2.7 Testing

| Technology | Purpose |
|------------|---------|
| **pytest** | Unit tests for RBAC and faithfulness scoring |

---

## 3. System Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                                     │
│   CLI (scripts/cli.py)          FastAPI (src/enterprise_rag/api/)        │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    PIPELINE (pipeline/orchestrator.py)                   │
│  authorize → block sensitive → route → retrieve → RBAC → rerank →     │
│  generate → faithfulness score → response                                │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │
        ┌───────────────────────┼───────────────────────┐
        ▼                       ▼                       ▼
┌───────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   ROUTING     │     │   RETRIEVAL     │     │   GENERATION    │
│ query_router  │     │ hybrid + rerank │     │ grounded_llm    │
│               │     │ query_rewrite   │     │ faithfulness    │
└───────────────┘     └────────┬────────┘     └─────────────────┘
                               │
                    ┌──────────┴──────────┐
                    ▼                     ▼
            ┌──────────────┐      ┌──────────────┐
            │ VectorStore  │      │  BM25Index   │
            │  (ChromaDB)  │      │  (in-memory) │
            └──────────────┘      └──────────────┘
                    ▲
                    │ ingest()
            ┌───────┴────────┐
            │ ingestion/     │
            │ chunker        │
            └────────────────┘
                    ▲
            ┌───────┴────────┐
            │  data/synthetic  │
            │  manifest.json   │
            └──────────────────┘
```

---

## 4. End-to-End Pipeline

### Phase A: Data Preparation (Offline)

| Step | Action | Component | Output |
|------|--------|-----------|--------|
| A1 | Generate sample enterprise files | `scripts/generate_synthetic_data.py` | PDFs, CSV, JSON, SQLite, Markdown under `data/synthetic/` |
| A2 | Define access policies per file | `data/synthetic/manifest.json` | Department, roles, source type per path |
| A3 | Register demo users | `data/users/users.json` | User ID, department, roles, clearance level |

### Phase B: Ingestion and Indexing (Offline)

| Step | Action | Component | Output |
|------|--------|-----------|--------|
| B1 | Walk data directory | `ingest_directory()` | Raw `DocumentChunk` objects |
| B2 | Parse by file type | `load_pdf`, `load_csv`, `load_json_logs`, `load_sqlite_dump`, `load_text_report` | Normalized chunks with ACL metadata |
| B3 | Infer sensitivity | `_infer_sensitivity()` | public / internal / confidential / restricted |
| B4 | Contextualize and split | `refine_chunks()`, `_contextualize()` | Smaller chunks with title/dept in text |
| B5 | Build BM25 index | `BM25Index.build()` | In-memory lexical index |
| B6 | Embed and store vectors | `VectorStore.upsert()` | ChromaDB collection with metadata |

**Command:** `python scripts/cli.py ingest [--reset]`

### Phase C: Query Processing (Online)

| Step | Order | Action | Component | Purpose |
|------|-------|--------|-----------|---------|
| C1 | 1 | Validate user | `RBACEngine.authorize_user()` | Reject unknown `user_id` |
| C2 | 2 | Block sensitive queries | `RBACEngine.is_sensitive_query()` | Prevent PII/credential fishing |
| C3 | 3 | Classify intent and route | `QueryRouter.route()` | Limit search to relevant silos |
| C4 | 4 | Hybrid retrieval | `HybridRetriever.retrieve()` | Fetch candidate chunks |
| C5 | 5 | RBAC filter (Chroma + app) | `chroma_access_filter()`, `filter_chunks()` | Remove unauthorized chunks |
| C6 | 6 | Rerank | `CrossEncoderReranker.rerank()` | Order by semantic relevance |
| C7 | 7 | Corrective retrieval (optional) | `rewrite_query()` + second retrieve | Recover from weak first pass |
| C8 | 8 | Generate answer | `GroundedGenerator.generate()` | LLM or extractive response |
| C9 | 9 | Score faithfulness | `faithfulness_score()` | Measure answer–citation overlap |
| C10 | 10 | Return response | `QueryResponse` | Answer, citations, trace, metrics |

**Command:** `python scripts/cli.py ask "..." --user dave.ops`  
**API:** `POST /query` with JSON body `{"question": "...", "user_id": "..."}`

---

## 5. Module Reference

### 5.1 Configuration — `src/enterprise_rag/config.py`

| Symbol | Purpose |
|--------|---------|
| `Settings` | Pydantic settings class loaded from environment / `.env` |
| `get_settings()` | Cached singleton accessor for configuration |

**Key settings:**

| Variable | Default | Purpose |
|----------|---------|---------|
| `EMBEDDING_MODEL` | `BAAI/bge-small-en-v1.5` | Hugging Face model for embeddings |
| `RERANKER_MODEL` | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Cross-encoder for reranking |
| `CHROMA_PERSIST_DIR` | `./storage/chroma` | Vector store location |
| `DATA_DIR` | `./data/synthetic` | Ingestion source directory |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | 512 / 64 | Text splitting parameters |
| `TOP_K_RETRIEVE` / `TOP_K_RERANK` | 24 / 8 | Retrieval pipeline widths |
| `HYBRID_ALPHA` | 0.55 | Weight for dense vs sparse fusion |

---

### 5.2 Data Models — `src/enterprise_rag/models/schemas.py`

| Model | Purpose |
|-------|---------|
| `DataSourceType` | Enum: pdf, csv, sql, json, report, compliance, operational |
| `Sensitivity` | Enum: public, internal, confidential, restricted |
| `DocumentChunk` | Atomic unit of indexed knowledge with ACL fields |
| `RetrievalHit` | Chunk plus dense, sparse, fused, and rerank scores |
| `Citation` | Source attribution attached to the final answer |
| `RetrievalTrace` | Audit metadata: intent, hit counts, latency, rewrite flag |
| `QueryRequest` | Incoming question + `user_id` |
| `QueryResponse` | Answer, citations, confidence, faithfulness, blocked flag, trace |
| `UserProfile` | Authenticated user attributes for RBAC |

---

### 5.3 Ingestion — `src/enterprise_rag/ingestion/loaders.py`

| Function | Purpose |
|----------|---------|
| `_infer_sensitivity(text)` | Heuristic classification of content sensitivity from keywords |
| `load_pdf(path, ...)` | Extract per-page text from PDF via PyPDF |
| `load_csv(path, ...)` | Convert each CSV row to a searchable text line |
| `load_json_logs(path, ...)` | Parse JSON arrays of events/alerts into chunks |
| `load_sqlite_dump(path, ...)` | Read all tables from SQLite; one chunk per row |
| `load_text_report(path, ...)` | Split Markdown/text files by paragraph |
| `ingest_directory(data_dir)` | Iterator over all files; reads `manifest.json` for ACL |

**Manifest entry example:**

```json
"csv/revenue_q3.csv": {
  "department": "finance",
  "allowed_roles": ["finance_analyst", "executive"],
  "source_type": "operational"
}
```

---

### 5.4 Indexing — `src/enterprise_rag/indexing/`

#### `chunker.py`

| Function | Purpose |
|----------|---------|
| `_split_text(text, chunk_size, overlap)` | Sliding-window text segmentation |
| `_contextualize(chunk)` | Prepend title, source type, department to improve embeddings |
| `refine_chunks(raw, settings)` | Split large chunks; preserve ACL metadata on sub-chunks |
| `content_hash(text)` | SHA-256 hash helper for deduplication (optional use) |

#### `vector_store.py` — Class `VectorStore`

| Method | Purpose |
|--------|---------|
| `embed(texts)` | Batch-encode texts with SentenceTransformer |
| `upsert(chunks)` | Store embeddings + metadata in ChromaDB |
| `query(query_text, n_results, source_types, access_filter)` | Semantic search with optional silo and RBAC filters |
| `count()` | Return number of indexed vectors |
| `reset()` | Delete and recreate the collection |

#### `bm25_index.py` — Class `BM25Index`

| Method | Purpose |
|--------|---------|
| `build(chunks)` | Tokenize corpus and initialize BM25Okapi |
| `search(query, top_k)` | Return top lexical matches with scores |
| `get_chunk(chunk_id)` | Lookup chunk by ID for fusion and RBAC |

---

### 5.5 Routing — `src/enterprise_rag/routing/query_router.py`

#### Class `QueryRouter`

| Method | Purpose |
|--------|---------|
| `route(question)` | Match regex intent patterns; return `(intent_name, list[DataSourceType])` |

**Intent categories:**

| Intent | Trigger keywords (examples) | Target silos |
|--------|----------------------------|--------------|
| `compliance_audit` | compliance, gdpr, sox, audit | compliance, json |
| `security_incident` | alert, breach, siem, threat | json, report |
| `financial_ops` | revenue, budget, kpi | csv, sql, operational |
| `hr_policy` | employee, leave, benefits | pdf, compliance |
| `technical` | api, deployment, latency | report, json, sql |
| `general_enterprise` | (fallback) | all source types |

---

### 5.6 Retrieval — `src/enterprise_rag/retrieval/`

#### `hybrid.py`

| Function / Class | Purpose |
|------------------|---------|
| `_reciprocal_rank_fusion(dense, sparse, k=60)` | Combine ranked lists using RRF scoring |
| `HybridRetriever.retrieve(...)` | Run dense + sparse search, fuse scores, return `RetrievalHit` list |

**Fusion formula (per chunk):**

```
combined = α × dense_score + (1 − α) × sparse_score + 0.25 × rrf_score
```

where `α = hybrid_alpha` (default 0.55).

#### `reranker.py` — Class `CrossEncoderReranker`

| Method | Purpose |
|--------|---------|
| `rerank(query, hits, top_k)` | Score (query, chunk) pairs; return top-k by cross-encoder |

#### `query_rewrite.py`

| Function | Purpose |
|----------|---------|
| `rewrite_query(query)` | Append domain synonyms when initial retrieval is weak |

---

### 5.7 RBAC — `src/enterprise_rag/rbac/policy.py`

#### Class `RBACEngine`

| Method | Purpose |
|--------|---------|
| `get_user(user_id)` | Load user profile from `data/users/users.json` |
| `authorize_user(user_id)` | Return `(UserProfile, error)` for pipeline entry |
| `can_access_chunk(user, chunk)` | Check clearance, role, and department rules |
| `filter_chunks(user, chunks)` | Remove chunks failing access checks |
| `is_sensitive_query(question)` | Block queries about SSN, passwords, etc. |
| `allowed_sensitivities(user)` | List sensitivity levels user may see |
| `chroma_access_filter(user)` | Build Chroma `where` clause for pre-filtering |

**Access rules (summary):**

1. User clearance must be ≥ chunk sensitivity level  
2. User must hold at least one role listed in `chunk.allowed_roles`  
3. User department must match chunk department, or user is `executive` / `security`

---

### 5.8 Generation — `src/enterprise_rag/generation/`

#### `grounded_llm.py` — Class `GroundedGenerator`

| Method | Purpose |
|--------|---------|
| `_build_context(hits)` | Format numbered context blocks and `Citation` objects |
| `_extractive_fallback(question, hits)` | Return top chunk text when OpenAI is unavailable |
| `generate(question, hits)` | Call OpenAI with grounded system prompt, or fallback |

#### `faithfulness.py`

| Function | Purpose |
|----------|---------|
| `_tokens(text)` | Extract alphanumeric tokens (length ≥ 4) |
| `faithfulness_score(answer, citations)` | Ratio of answer tokens found in cited excerpts (0–1) |

---

### 5.9 Pipeline — `src/enterprise_rag/pipeline/orchestrator.py`

#### Class `EnterpriseRAGPipeline`

| Method | Purpose |
|--------|---------|
| `__init__(settings)` | Wire all subsystems; lazy-load reranker and retriever |
| `ingest(data_dir, reset)` | Full indexing pipeline (Phase B) |
| `_retrieve_and_filter(question, user, sources, top_k)` | Hybrid retrieve with Chroma RBAC + post-filter |
| `query(request)` | Full online pipeline (Phase C); returns `QueryResponse` |

---

### 5.10 API — `src/enterprise_rag/api/main.py`

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/health` | GET | Service status and indexed chunk count |
| `/ingest` | POST | Trigger ingestion; optional `data_dir`, `reset` |
| `/query` | POST | Run RAG pipeline; body = `QueryRequest` |
| `/users` | GET | List configured demo users |

**Lifecycle:** On startup, if Chroma is empty and `data_dir` exists, auto-ingest runs once.

---

## 6. Data Model

### 6.1 Directory Layout

```
enterprise-rag/
├── data/
│   ├── synthetic/          # Enterprise documents and tables
│   │   ├── manifest.json   # Per-file ACL and source type
│   │   ├── documents/      # HR, security policies (.md)
│   │   ├── reports/        # Ops and executive reports
│   │   ├── csv/            # Revenue, headcount
│   │   ├── json/           # Alerts, audit trails
│   │   └── db/             # SQLite operational data
│   ├── users/
│   │   └── users.json      # Demo user profiles
│   └── eval/
│       └── golden_queries.json
├── storage/chroma/         # Created at runtime (vector index)
├── src/enterprise_rag/     # Application source code
├── scripts/                # CLI, eval, data generation, demo
├── tests/                  # Unit tests
└── docs/                   # This documentation
```

### 6.2 DocumentChunk Fields

| Field | Description |
|-------|-------------|
| `chunk_id` | Unique identifier (e.g. `csv:revenue_q3:0#1`) |
| `text` | Searchable content (may include contextual header) |
| `source_type` | Data silo category |
| `source_path` | Original file path |
| `title` | Human-readable label |
| `department` | Owning business unit |
| `allowed_roles` | Roles permitted to read this chunk |
| `sensitivity` | Classification level |
| `metadata` | Extra fields (page number, row index, table name) |

---

## 7. Configuration

Copy `.env.example` to `.env`:

```env
OPENAI_API_KEY=              # Optional; enables generative answers
OPENAI_MODEL=gpt-4o-mini
EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
RERANKER_MODEL=cross-encoder/ms-marco-MiniLM-L-6-v2
CHROMA_PERSIST_DIR=./storage/chroma
DATA_DIR=./data/synthetic
LOG_LEVEL=INFO
```

Set `PYTHONPATH=./src` when running scripts outside the CLI.

---

## 8. Scripts and Deployment

| Script | Purpose |
|--------|---------|
| `scripts/generate_synthetic_data.py` | Create demo datasets and user registry |
| `scripts/cli.py ingest` | Index all data into Chroma + BM25 |
| `scripts/cli.py ask` | Run a single query from the terminal |
| `scripts/cli.py serve` | Start Uvicorn on port 8000 |
| `scripts/eval.py` | Run golden-set test cases; report pass/fail |
| `scripts/demo.sh` | Sequential demo of RBAC and retrieval |

**Docker:**

```bash
docker compose up --build
# API available at http://localhost:8000
```

---

## 9. Security Model

### 9.1 Layers

```
User Query
    │
    ▼
[1] User authentication (user_id lookup)
    │
    ▼
[2] Sensitive query policy (pattern blocklist)
    │
    ▼
[3] Chroma metadata filter (clearance + department)
    │
    ▼
[4] Application RBAC filter (role + department rules)
    │
    ▼
[5] Grounded generation (context-only prompt)
    │
    ▼
[6] Faithfulness score (detect unsupported tokens)
```

### 9.2 Demo Users

| user_id | Department | Clearance | Typical access |
|---------|------------|-----------|----------------|
| `alice.hr` | hr | confidential | HR docs, headcount |
| `bob.finance` | finance | confidential | Revenue, audits |
| `carol.security` | security | restricted | Alerts, security policy |
| `dave.ops` | operations | internal | Ops reports, deployments |
| `eve.exec` | executive | restricted | All sources including merger brief |

---

## 10. Evaluation

### 10.1 Golden-Set Tests

File: `data/eval/golden_queries.json`  
Runner: `python scripts/eval.py`

| Test ID | Validates |
|---------|-----------|
| `ops_latency` | Correct retrieval for operations user |
| `finance_revenue` | Finance CSV access |
| `security_alerts` | JSON alert retrieval |
| `rbac_merger_denied` | Ops user cannot see merger sources |
| `exec_merger_allowed` | Executive can see restricted merger doc |
| `sensitive_blocked` | SSN query blocked |
| `hr_headcount` | HR CSV access |

### 10.2 Response Metrics

| Metric | Source | Meaning |
|--------|--------|---------|
| `confidence` | Reranker / fusion scores | Retrieval quality proxy |
| `faithfulness` | `faithfulness_score()` | Answer token overlap with citations |
| `trace.latency_ms` | Pipeline timer | End-to-end response time |
| `trace.hits_*` | Pipeline counters | Retrieval funnel for debugging |

---

## Appendix A: Sequence Diagram (Query Flow)

```mermaid
sequenceDiagram
    participant U as User/Client
    participant P as EnterpriseRAGPipeline
    participant R as RBACEngine
    participant Q as QueryRouter
    participant H as HybridRetriever
    participant X as CrossEncoderReranker
    participant G as GroundedGenerator

    U->>P: QueryRequest(question, user_id)
    P->>R: authorize_user()
    alt unknown user
        P-->>U: blocked response
    end
    P->>R: is_sensitive_query()
    alt sensitive
        P-->>U: blocked response
    end
    P->>Q: route(question)
    P->>H: retrieve(question, sources, access_filter)
    P->>R: filter_chunks()
    P->>X: rerank(hits)
    opt weak results
        P->>H: retrieve(rewritten_query)
    end
    P->>G: generate(question, hits)
    P->>P: faithfulness_score()
    P-->>U: QueryResponse
```

---

## Appendix B: Glossary

| Term | Definition |
|------|------------|
| **RAG** | Retrieval-Augmented Generation — LLM answers using retrieved documents |
| **RBAC** | Role-Based Access Control |
| **BM25** | Best Matching 25 — probabilistic keyword ranking function |
| **RRF** | Reciprocal Rank Fusion — method to merge multiple ranked lists |
| **Cross-encoder** | Model that jointly encodes query and document for relevance scoring |
| **Chunk** | Fixed-size text segment stored in the index |
| **Silo** | Isolated enterprise data source (e.g. finance CSV vs security JSON) |

---

*For quick setup instructions, see the project [README](../README.md).*
