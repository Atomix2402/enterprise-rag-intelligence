# Enterprise RAG Intelligence

Production-grade **Retrieval-Augmented Generation** for enterprise data silos with **strict RBAC**, **hybrid retrieval**, **query routing**, and **grounded answers with citations**.

| Document | Description |
|----------|-------------|
| [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md) | Full technical reference |
| [docs/EXECUTIVE_SUMMARY.md](docs/EXECUTIVE_SUMMARY.md) | One-page executive summary |
| [docs/PROJECT_OUTLINE.md](docs/PROJECT_OUTLINE.md) | PDF-style structured outline |
| [docs/executive_summary.html](docs/executive_summary.html) | **Visual one-pager** — open in browser → **Save as PDF** |
| [docs/NO_OPENAI_SETUP.md](docs/NO_OPENAI_SETUP.md) | **No OpenAI required** — Ollama + template explain mode |

```bash
open docs/executive_summary.html   # macOS — click "Save as PDF" button
```

## Architecture

```mermaid
flowchart LR
    Q[User Query] --> RBAC[RBAC Gate]
    RBAC --> Router[Intent Router]
    Router --> Hybrid[Hybrid Retriever]
    Hybrid --> Dense[Chroma + BGE]
    Hybrid --> Sparse[BM25]
    Dense --> RRF[RRF Fusion]
    Sparse --> RRF
    RRF --> Filter[RBAC Filter]
    Filter --> Rerank[Cross-Encoder]
    Rerank --> LLM[Grounded Generator]
    LLM --> Out[Answer + Citations]
```

## Features

| Capability | Implementation |
|------------|----------------|
| Multi-format ingestion | PDF, CSV, SQLite, JSON, Markdown reports |
| Hybrid search | Dense (BGE) + BM25 + Reciprocal Rank Fusion |
| Query routing | Regex intent router → target silos |
| RBAC | Role, department, clearance-level filtering |
| Sensitive query block | Pattern-based guardrails |
| Reranking | `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| Explainability | Retrieval trace, citations, confidence, **explain mode** |
| LLM (no OpenAI) | Ollama (free/local) or template explanations |
| API | FastAPI `/query`, `/ingest`, `/health` |

## Quick Start

```bash
cd enterprise-rag
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Generate synthetic enterprise data
python scripts/generate_synthetic_data.py

# Ingest & ask — NO OpenAI key required
python scripts/cli.py ingest
python scripts/cli.py ask "What was Q3 API latency?" --user dave.ops

# Explain concepts, why it works, vs naive RAG, challenge edge
python scripts/cli.py ask "Explain hybrid retrieval and RBAC" --explain

# Optional: free local LLM — install Ollama, then: ollama pull llama3.2:3b
python scripts/cli.py serve
```

See **[docs/NO_OPENAI_SETUP.md](docs/NO_OPENAI_SETUP.md)** for Ollama setup.

## Demo Users

| user_id | Department | Can see |
|---------|------------|---------|
| `alice.hr` | HR | HR docs, headcount |
| `bob.finance` | Finance | Revenue CSV, audits |
| `carol.security` | Security | Alerts, security policy |
| `dave.ops` | Operations | Ops reports, deployments DB |
| `eve.exec` | Executive | All including merger brief |

## API

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "List high severity security alerts", "user_id": "carol.security"}'
```

## Project Layout

```
enterprise-rag/
├── data/              # synthetic datasets, users, policies
├── scripts/           # CLI, data generator
├── src/enterprise_rag/
│   ├── ingestion/     # multi-format loaders
│   ├── indexing/      # chunking, Chroma, BM25
│   ├── rbac/          # access control
│   ├── routing/       # silo router
│   ├── retrieval/     # hybrid + rerank
│   ├── generation/    # grounded LLM
│   ├── pipeline/      # orchestrator
│   └── api/           # FastAPI
└── storage/           # Chroma persistence (created at runtime)
```

## Security Notes

- RBAC is enforced **in Chroma metadata filters** and **again after retrieval** (defense in depth).
- Sensitive queries (SSN, passwords, etc.) are blocked before retrieval.
- Restricted documents require `executive` or `security_analyst` roles.

## Evaluation and demo

```bash
bash scripts/demo.sh
python scripts/eval.py
docker compose up --build
```
