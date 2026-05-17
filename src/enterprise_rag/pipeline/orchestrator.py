from __future__ import annotations

import time
from pathlib import Path

from enterprise_rag.config import Settings, get_settings
from enterprise_rag.generation.explainer import wants_explanation
from enterprise_rag.generation.faithfulness import faithfulness_score
from enterprise_rag.generation.grounded_llm import GroundedGenerator
from enterprise_rag.indexing.bm25_index import BM25Index
from enterprise_rag.indexing.chunker import refine_chunks
from enterprise_rag.indexing.vector_store import VectorStore
from enterprise_rag.ingestion.loaders import ingest_directory
from enterprise_rag.models.schemas import (
    DocumentChunk,
    QueryRequest,
    QueryResponse,
    RetrievalHit,
    RetrievalTrace,
    UserProfile,
)
from enterprise_rag.rbac.policy import RBACEngine
from enterprise_rag.retrieval.hybrid import HybridRetriever
from enterprise_rag.retrieval.query_rewrite import rewrite_query
from enterprise_rag.retrieval.reranker import CrossEncoderReranker
from enterprise_rag.routing.query_router import QueryRouter


class EnterpriseRAGPipeline:
    """Orchestrate routing, retrieval, access control, and generation."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self.rbac = RBACEngine(self.settings.users_dir)
        self.router = QueryRouter()
        self.vector_store = VectorStore(self.settings)
        self.bm25 = BM25Index()
        self.chunk_registry: dict[str, DocumentChunk] = {}
        self._reranker: CrossEncoderReranker | None = None
        self._retriever: HybridRetriever | None = None
        self._generator = GroundedGenerator(self.settings)

    @property
    def reranker(self) -> CrossEncoderReranker:
        if self._reranker is None:
            self._reranker = CrossEncoderReranker(self.settings)
        return self._reranker

    @property
    def retriever(self) -> HybridRetriever:
        if self._retriever is None:
            self._retriever = HybridRetriever(
                self.settings,
                self.vector_store,
                self.bm25,
                self.chunk_registry,
            )
        return self._retriever

    def ingest(self, data_dir: Path | None = None, reset: bool = False) -> int:
        data_dir = data_dir or self.settings.data_dir
        if reset:
            self.vector_store.reset()
            self.chunk_registry.clear()

        raw = list(ingest_directory(data_dir))
        chunks = refine_chunks(raw, self.settings)
        self.chunk_registry = {c.chunk_id: c for c in chunks}
        self.bm25.build(chunks)

        batch_size = 64
        total = 0
        for i in range(0, len(chunks), batch_size):
            total += self.vector_store.upsert(chunks[i : i + batch_size])
        return total

    def _retrieve_and_filter(
        self,
        question: str,
        user: UserProfile,
        sources: list,
        top_k: int | None,
    ) -> tuple[list[RetrievalHit], int]:
        access_filter = self.rbac.chroma_access_filter(user)
        hits = self.retriever.retrieve(
            question,
            source_types=sources,
            top_k=top_k,
            user=user,
            access_filter=access_filter,
        )
        considered = len(hits)
        allowed_ids = {c.chunk_id for c in self.rbac.filter_chunks(user, [h.chunk for h in hits])}
        hits = [h for h in hits if h.chunk.chunk_id in allowed_ids]
        return hits, considered

    def query(self, request: QueryRequest) -> QueryResponse:
        t0 = time.perf_counter()
        user, err = self.rbac.authorize_user(request.user_id)
        if user is None:
            return QueryResponse(
                answer="Access denied.",
                citations=[],
                confidence=0.0,
                blocked=True,
                block_reason=err,
                trace=RetrievalTrace(
                    query=request.question,
                    routed_sources=[],
                    intent="unauthorized",
                    hits_considered=0,
                    hits_after_rbac=0,
                    hits_after_rerank=0,
                    latency_ms=0.0,
                ),
            )

        sensitive, reason = self.rbac.is_sensitive_query(request.question)
        if sensitive:
            return QueryResponse(
                answer="This query was blocked by the security policy. Please contact your administrator.",
                citations=[],
                confidence=0.0,
                blocked=True,
                block_reason=reason,
                trace=RetrievalTrace(
                    query=request.question,
                    routed_sources=[],
                    intent="blocked_sensitive",
                    hits_considered=0,
                    hits_after_rbac=0,
                    hits_after_rerank=0,
                    latency_ms=(time.perf_counter() - t0) * 1000,
                ),
            )

        intent, sources = self.router.route(request.question)
        question = request.question
        rewritten = False
        passes = 1

        hits, considered = self._retrieve_and_filter(
            question, user, sources, request.top_k
        )
        hits = self.reranker.rerank(question, hits)

        # Corrective retrieval: one rewrite pass if nothing usable after rerank
        if len(hits) < 2:
            alt = rewrite_query(question)
            if alt != question:
                rewritten = True
                passes = 2
                extra, _ = self._retrieve_and_filter(alt, user, sources, request.top_k)
                extra = self.reranker.rerank(alt, extra)
                seen = {h.chunk.chunk_id for h in hits}
                for h in extra:
                    if h.chunk.chunk_id not in seen:
                        hits.append(h)
                hits = sorted(
                    hits,
                    key=lambda h: h.rerank_score or h.fused_score,
                    reverse=True,
                )[: self.settings.top_k_rerank]

        after_rbac = len(hits)
        after_rerank = len(hits)

        if after_rerank == 0:
            return QueryResponse(
                answer=(
                    "No information matching your query was found in sources "
                    "you are authorized to access."
                ),
                citations=[],
                confidence=0.0,
                blocked=False,
                trace=RetrievalTrace(
                    query=request.question,
                    routed_sources=sources,
                    intent=intent,
                    hits_considered=considered,
                    hits_after_rbac=after_rbac,
                    hits_after_rerank=after_rerank,
                    latency_ms=(time.perf_counter() - t0) * 1000,
                    query_rewritten=rewritten,
                    retrieval_passes=passes,
                ),
            )

        explain = wants_explanation(request.question, request.mode)
        answer, citations, confidence, llm_provider = self._generator.generate(
            question,
            hits,
            explain=explain,
            intent=intent,
        )
        faith = faithfulness_score(answer, citations)

        return QueryResponse(
            answer=answer,
            citations=citations,
            confidence=confidence,
            faithfulness=faith,
            explain_mode=explain,
            llm_provider=llm_provider,
            blocked=False,
            trace=RetrievalTrace(
                query=request.question,
                routed_sources=sources,
                intent=intent,
                hits_considered=considered,
                hits_after_rbac=after_rbac,
                hits_after_rerank=after_rerank,
                latency_ms=(time.perf_counter() - t0) * 1000,
                query_rewritten=rewritten,
                retrieval_passes=passes,
            ),
        )
