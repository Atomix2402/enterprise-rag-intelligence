from __future__ import annotations

import re

from enterprise_rag.models.schemas import Citation, DataSourceType, RetrievalHit

EXPLAIN_TRIGGERS = re.compile(
    r"\b(explain|why|how does|how do|compare|comparison|advantage|benefit|"
    r"edge|vs\.?|versus|better than|why not|concept|what is|what are|"
    r"difference|drawback|limitation|naive)\b",
    re.I,
)


def wants_explanation(question: str, mode: str) -> bool:
    if mode == "explain":
        return True
    if mode == "answer":
        return False
    return bool(EXPLAIN_TRIGGERS.search(question))


def _evidence_section(hits: list[RetrievalHit], citations: list[Citation]) -> str:
    if not hits:
        return "_No matching documents in your authorized sources for this topic._\n"
    lines = ["### Evidence from your data (authorized sources)\n"]
    for i, (hit, cite) in enumerate(zip(hits, citations), 1):
        excerpt = cite.excerpt[:350]
        lines.append(
            f"**[{i}] {hit.chunk.title}** ({hit.chunk.source_type.value}, "
            f"dept={hit.chunk.department})\n> {excerpt}\n"
        )
    return "\n".join(lines)


def _topic_from_question(q: str) -> list[str]:
    q = q.lower()
    topics: list[str] = []
    mapping = {
        "hybrid": ["hybrid", "bm25", "dense", "sparse", "rrf", "fusion", "embedding"],
        "rbac": ["rbac", "access", "permission", "role", "clearance", "authorized", "security"],
        "routing": ["route", "router", "intent", "silo"],
        "rerank": ["rerank", "cross-encoder", "cross encoder"],
        "rag": ["rag", "retrieval", "augmented", "hallucin"],
        "challenge": ["challenge", "enterprise", "silo", "multi-source", "competition"],
        "naive": ["naive", "simple rag", "vector only", "basic"],
    }
    for topic, keys in mapping.items():
        if any(k in q for k in keys):
            topics.append(topic)
    if not topics:
        topics = ["rag", "challenge"]
    return topics


CONCEPT_BLOCKS: dict[str, str] = {
    "rag": """### What is RAG (Retrieval-Augmented Generation)?

RAG answers questions by **retrieving relevant documents first**, then generating text only from that context. The model does not rely on memory alone, which reduces hallucinations in enterprise settings where facts must come from internal records.""",

    "hybrid": """### Hybrid retrieval (dense + BM25 + RRF)

| Method | Strength | Weakness |
|--------|----------|----------|
| **Dense (BGE embeddings)** | Paraphrases, semantic similarity | Misses exact IDs, codes, SKUs |
| **BM25 (lexical)** | Exact tokens, names, numbers | Misses rephrased questions |
| **RRF fusion** | Combines both rank lists fairly | Needs both indexes |

**Why it works:** Enterprise queries mix both styles (“API latency” vs incident ID `SEC-1001`). Hybrid search raises recall before reranking trims precision.""",

    "rerank": """### Cross-encoder reranking

Bi-encoders (embedding search) score query and document **separately**. A **cross-encoder** scores the **pair together**, which is slower but far more accurate for the top results. We retrieve ~24 candidates, rerank to top 8, then generate—balancing speed and quality.""",

    "rbac": """### RBAC (Role-Based Access Control)

Each chunk stores `department`, `allowed_roles`, and `sensitivity`. At query time:

1. **Chroma metadata filter** — drops chunks above user clearance / wrong department early  
2. **Application filter** — verifies roles and department rules again  

**Why it matters:** Retrieval-only RAG can fetch restricted text into the prompt before filtering—this design filters **before** generation and blocks sensitive **questions** (e.g. SSN fishing).""",

    "routing": """### Query-aware routing

A lightweight intent router maps keywords to **data silos** (finance CSV, security JSON, HR PDFs). That avoids searching irrelevant indexes and improves precision for multi-silo enterprises.""",

    "naive": """### Why naive RAG is weak here

| Naive approach | Problem in enterprise |
|----------------|----------------------|
| Single vector DB only | Misses exact log IDs and numeric fields |
| No RBAC | Cross-department data leaks into answers |
| No reranking | Top-k by embedding alone is noisy |
| No routing | Searches all silos; dilutes relevant hits |
| Raw LLM (no RAG) | Hallucinates policies and figures |
| No citations | Not auditable for compliance |""",

    "challenge": """### Fit for the Enterprise RAG challenge

This scenario requires **multi-format ingestion**, **cross-silo reasoning**, **RBAC**, and **explainable** outputs. The pipeline maps directly:

- PDFs, CSV, SQL, JSON → unified chunk index  
- Hybrid + rerank → accurate retrieval across silos  
- RBAC + sensitive-query block → security requirement  
- Citations + trace + faithfulness → explainability requirement""",
}


COMPARISON_BLOCK = """### How this solution compares

| Capability | This system | Typical demo RAG |
|------------|-------------|------------------|
| Data silos | PDF, CSV, SQL, JSON, reports | Often one file type |
| Retrieval | BGE + BM25 + RRF + rerank | Vector-only |
| Security | Dual RBAC + query blocklist | Often none |
| Explainability | Citations, trace, faithfulness | Answer text only |
| Offline LLM | Ollama or template (no OpenAI) | Requires paid API |
| Evaluation | 7 golden tests with RBAC cases | Manual demos only |"""


EDGE_BLOCK = """### Competitive edge for this challenge

1. **Security is implemented, not described** — enforced in Chroma filters and post-retrieval checks, with eval cases for merger denial and SSN blocking.  
2. **Retrieval quality** — hybrid fusion + cross-encoder rerank beats single-vector baselines on mixed enterprise queries.  
3. **Operational readiness** — FastAPI, Docker, CLI, eval script, and documentation.  
4. **Works without training or OpenAI** — pre-trained embedders; optional free local Ollama; template mode always available.  
5. **Corrective retrieval** — query rewrite pass when the first retrieval is weak."""


BENEFITS_BLOCK = """### Benefits in an enterprise scenario

- **One interface** over HR, finance, security, and ops data  
- **Department isolation** — finance analysts do not see executive merger briefs  
- **Audit trail** — every answer links to source chunks and retrieval metadata  
- **Lower hallucination risk** — answers grounded in retrieved, authorized text  
- **No fine-tuning budget** — uses strong open embedding and reranker models"""


def build_template_explanation(
    question: str,
    hits: list[RetrievalHit],
    citations: list[Citation],
    *,
    intent: str,
) -> str:
    topics = _topic_from_question(question)
    parts = [
        "## Answer overview\n",
        _evidence_section(hits, citations),
    ]

    for topic in topics:
        if topic in CONCEPT_BLOCKS:
            parts.append(CONCEPT_BLOCKS[topic])

    parts.extend([COMPARISON_BLOCK, BENEFITS_BLOCK, EDGE_BLOCK])

    parts.append(
        f"\n### How this run maps to your question\n"
        f"- **Detected intent:** `{intent}`\n"
        f"- **Retrieved chunks:** {len(hits)}\n"
        f"- **Explain mode:** template (no API key required; install Ollama for richer prose)\n"
    )
    return "\n".join(parts)


EXPLAIN_SYSTEM = """You are an expert enterprise AI engineer explaining a RAG system.
Use ONLY the provided context for factual claims about company data.
You MAY use general ML/RAG knowledge to explain concepts, comparisons, and architecture.
Structure your reply with clear headings:
1. Direct answer (from context)
2. Concept explanation
3. Why this approach works
4. Why naive/simple alternatives fail for enterprise
5. Benefits for this scenario
6. Edge for an enterprise RAG challenge
Cite sources as [n] when referring to context. Be concise and professional."""


def build_explain_user_prompt(question: str, context: str, intent: str) -> str:
    return (
        f"Context from authorized documents:\n{context}\n\n"
        f"Detected routing intent: {intent}\n\n"
        f"User question: {question}\n\n"
        "Explain concepts, why the approach works, weaknesses of naive alternatives, "
        "enterprise benefits, and competitive edge for this challenge."
    )
