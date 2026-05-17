<p align="center">
  <strong style="font-size: 1.4em;">Enterprise RAG Intelligence</strong><br/>
  <em>Secure multi-silo knowledge assistant for the modern enterprise</em>
</p>

<p align="center">
  <strong>Hybrid retrieval</strong> &nbsp;·&nbsp;
  <strong>Strict RBAC</strong> &nbsp;·&nbsp;
  <strong>Grounded answers</strong> &nbsp;·&nbsp;
  <strong>Production API</strong>
</p>

<p align="center">
  <strong>Category:</strong> Enterprise AI / Secure RAG &nbsp;|&nbsp;
  <strong>Stack:</strong> Python · ChromaDB · FastAPI &nbsp;|&nbsp;
  <strong>Training:</strong> None required
</p>

---

## The Problem

Enterprise knowledge lives in **disconnected silos**: PDFs, databases, JSON logs, compliance records, and operational reports. Employees need **one natural-language interface** that never leaks unauthorized data.

## The Solution

A **production-style RAG pipeline** that ingests heterogeneous sources, routes queries by intent, retrieves with hybrid search, enforces role-based access, and returns **auditable answers with citations**.

```text
Employee question -> RBAC gate -> Intent router -> Hybrid search -> Rerank -> Grounded answer + citations
```

## Enterprise AI Readiness

| Production focus | This project |
|------------------|--------------|
| Workflow-ready AI | Modular pipeline exposed through CLI and REST API |
| Enterprise trust | RBAC, sensitive-query blocking, faithfulness score |
| Integrations | FastAPI endpoints; silo routing models multi-system connectors |
| Human-AI collaboration | Citations, confidence, retrieval traces |

## Core Capabilities

| Phase | What happens |
|-------|--------------|
| **Ingest** | CSV, SQLite, JSON, Markdown, and reports become a chunked index |
| **Retrieve** | BGE embeddings + BM25 + Reciprocal Rank Fusion |
| **Secure** | Role, department, clearance; Chroma + app-layer RBAC |
| **Answer** | Local/fallback generation or optional LLM, with citations attached |

## Quality Metrics

- **Golden tests** for retrieval, RBAC denial, executive access, and sensitive-query blocking
- **Faithfulness score** for answer-to-citation overlap
- **Retrieval trace** with intent, hit funnel, and latency

```bash
python scripts/eval.py
```

## RBAC Demo

| User | Merger valuation | API latency | SSN query |
|------|------------------|-------------|-----------|
| `dave.ops` | Denied | Allowed | - |
| `eve.exec` | Allowed | Allowed | - |
| `alice.hr` | - | - | Blocked |

## Technology

| Layer | Choice |
|-------|--------|
| Embeddings | BAAI/bge-small-en-v1.5 |
| Vector store | ChromaDB |
| Lexical search | BM25 + Reciprocal Rank Fusion |
| Rerank | cross-encoder/ms-marco-MiniLM-L-6-v2 |
| API | FastAPI + Docker |

## Quick Start

```bash
pip install -r requirements.txt
python scripts/generate_synthetic_data.py
python scripts/cli.py ingest --reset
python scripts/eval.py
```

## Related Docs

| File | Purpose |
|------|---------|
| [DOCUMENTATION.md](./DOCUMENTATION.md) | Full technical reference |
| [PROJECT_OUTLINE.md](./PROJECT_OUTLINE.md) | Structured outline |
| [executive_summary.html](./executive_summary.html) | Visual one-pager |

<p align="center"><em>Secure retrieval first. Generation second. Audit always.</em></p>
