# Enterprise RAG Intelligence — Project Outline

**Document type:** Technical outline (PDF export)  
**Version:** 1.0.0  
**Author:** Enterprise RAG Team  
**Date:** May 2026

---

## Document control

| Item | Detail |
|------|--------|
| Full documentation | `docs/DOCUMENTATION.md` |
| Executive summary | `docs/EXECUTIVE_SUMMARY.md` |
| Print-ready PDF | Open `docs/executive_summary.html` → Print → Save as PDF |
| Repository | `enterprise-rag` |

---

## I. Executive overview

### I.1 Purpose

Build a secure, context-aware Retrieval-Augmented Generation system for enterprise data silos with strict Role-Based Access Control (RBAC).

### I.2 Objectives

1. Multi-format ingestion (PDF, CSV, SQL, JSON, reports)  
2. Intelligent cross-silo retrieval (hybrid search + reranking)  
3. Grounded answers with source attribution  
4. Enterprise-grade security and explainability  
5. Deployable API without custom model training  

### I.3 Key outcomes

- End-to-end pipeline from raw data to cited answers  
- Reproducible evaluation suite (7 golden cases)  
- Dockerized REST API for integration  

---

## II. Technology stack

### II.1 Languages and frameworks

- Python 3.11+  
- FastAPI, Uvicorn, Pydantic, Typer  

### II.2 AI and retrieval

| Component | Technology | Role |
|-----------|------------|------|
| Embeddings | sentence-transformers (BGE-small) | Semantic search |
| Vector DB | ChromaDB | Persistent index + metadata filters |
| Lexical search | rank-bm25 | Keyword matching |
| Fusion | Reciprocal Rank Fusion (RRF) | Merge dense + sparse ranks |
| Reranking | Cross-encoder (MS MARCO MiniLM) | Precision at top-k |
| Generation | OpenAI API (optional) | Natural-language answers |

### II.3 Data processing

- PyPDF, pandas, sqlite3, json  

### II.4 Operations

- Docker, docker-compose  
- pytest for unit tests  

---

## III. System architecture

### III.1 Layers

1. **Client** — CLI, REST API  
2. **Pipeline** — Orchestrator (`EnterpriseRAGPipeline`)  
3. **Services** — Routing, retrieval, RBAC, generation  
4. **Storage** — ChromaDB vectors, in-memory BM25  
5. **Data** — Synthetic enterprise corpus + user registry  

### III.2 Data flow (ingestion)

```
Raw files → Loaders → DocumentChunk → Contextualize → Split → BM25 build + Chroma upsert
```

### III.3 Data flow (query)

```
QueryRequest → Authorize → Sensitive check → Route → Hybrid retrieve → RBAC filter
→ Rerank → [Optional rewrite] → Generate → Faithfulness → QueryResponse
```

---

## IV. Pipeline steps (detailed)

### IV.1 Phase A — Data preparation

| Step | Function / script | Purpose |
|------|-------------------|---------|
| A1 | `generate_synthetic_data.py` | Create demo enterprise files |
| A2 | `manifest.json` | Per-file department, roles, source type |
| A3 | `users.json` | Demo user profiles and clearance |

### IV.2 Phase B — Indexing

| Step | Function | Purpose |
|------|----------|---------|
| B1 | `ingest_directory()` | Discover and load all files |
| B2 | `load_pdf`, `load_csv`, etc. | Format-specific parsing |
| B3 | `_infer_sensitivity()` | Classify content sensitivity |
| B4 | `refine_chunks()` | Contextual headers + text splitting |
| B5 | `BM25Index.build()` | Lexical index |
| B6 | `VectorStore.upsert()` | Vector embeddings in Chroma |

### IV.3 Phase C — Query execution

| Step | Function | Purpose |
|------|----------|---------|
| C1 | `authorize_user()` | Validate user_id |
| C2 | `is_sensitive_query()` | Block dangerous query patterns |
| C3 | `QueryRouter.route()` | Select data silos by intent |
| C4 | `HybridRetriever.retrieve()` | Dense + sparse + fusion |
| C5 | `chroma_access_filter()` + `filter_chunks()` | RBAC enforcement |
| C6 | `CrossEncoderReranker.rerank()` | Re-order by relevance |
| C7 | `rewrite_query()` | Second pass if weak results |
| C8 | `GroundedGenerator.generate()` | Produce answer from context |
| C9 | `faithfulness_score()` | Score answer–citation alignment |
| C10 | Return `QueryResponse` | Answer, citations, trace, metrics |

---

## V. Module catalog

### V.1 `enterprise_rag.config`

- `Settings`, `get_settings()` — environment configuration  

### V.2 `enterprise_rag.models.schemas`

- `DocumentChunk`, `QueryRequest`, `QueryResponse`, `RetrievalTrace`, `Citation`, `UserProfile`  

### V.3 `enterprise_rag.ingestion.loaders`

- `load_pdf`, `load_csv`, `load_json_logs`, `load_sqlite_dump`, `load_text_report`, `ingest_directory`  

### V.4 `enterprise_rag.indexing`

- `chunker.refine_chunks` — split and contextualize  
- `vector_store.VectorStore` — Chroma operations  
- `bm25_index.BM25Index` — lexical search  

### V.5 `enterprise_rag.routing.query_router`

- `QueryRouter.route` — intent-based silo selection  

### V.6 `enterprise_rag.retrieval`

- `hybrid.HybridRetriever` — fusion retrieval  
- `reranker.CrossEncoderReranker` — cross-encoder rerank  
- `query_rewrite.rewrite_query` — corrective expansion  

### V.7 `enterprise_rag.rbac.policy`

- `RBACEngine` — authorization, filtering, Chroma filters  

### V.8 `enterprise_rag.generation`

- `grounded_llm.GroundedGenerator` — LLM / extractive answers  
- `faithfulness.faithfulness_score` — overlap metric  

### V.9 `enterprise_rag.pipeline.orchestrator`

- `EnterpriseRAGPipeline.ingest`, `.query` — main workflows  

### V.10 `enterprise_rag.api.main`

- `GET /health`, `POST /ingest`, `POST /query`, `GET /users`  

---

## VI. Security model

### VI.1 Controls

1. User authentication (registry lookup)  
2. Sensitive query blocklist  
3. Chroma metadata pre-filter (clearance, department)  
4. Application-level RBAC (roles, departments)  
5. Grounded generation prompt  
6. Faithfulness scoring  

### VI.2 Sensitivity levels

`public` → `internal` → `confidential` → `restricted`

---

## VII. Evaluation and demo

### VII.1 Golden-set tests (`data/eval/golden_queries.json`)

- Operations, finance, security retrieval  
- RBAC merger denial / executive allow  
- Sensitive query block  
- HR headcount  

### VII.2 Scripts

| Script | Purpose |
|--------|---------|
| `scripts/eval.py` | Automated pass/fail report |
| `scripts/demo.sh` | Live demonstration sequence |
| `scripts/cli.py` | Interactive CLI |

---

## VIII. Deployment

### VIII.1 Local

```bash
pip install -r requirements.txt
python scripts/cli.py serve
```

### VIII.2 Docker

```bash
docker compose up --build
```

### VIII.3 Environment variables

- `OPENAI_API_KEY` (optional)  
- `EMBEDDING_MODEL`, `CHROMA_PERSIST_DIR`, `DATA_DIR`  

---

## IX. Future enhancements

1. RAGAS / DeepEval metrics  
2. LLM-based query router and agent orchestration  
3. Text-to-SQL tool for structured silos  
4. Persistent audit log store  
5. Stronger role metadata in Chroma filters  

---

## X. Appendices

- **Appendix A:** Glossary (RAG, RBAC, RRF, BM25) — see `DOCUMENTATION.md`  
- **Appendix B:** Sequence diagram — see `DOCUMENTATION.md`  
- **Appendix C:** API request/response examples — see `README.md`  

---

*End of outline — export via `executive_summary.html` or print this document from your editor.*
