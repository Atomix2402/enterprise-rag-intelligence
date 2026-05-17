from __future__ import annotations

from typing import Any

from enterprise_rag.config import Settings
from enterprise_rag.indexing.bm25_index import BM25Index
from enterprise_rag.indexing.vector_store import VectorStore
from enterprise_rag.models.schemas import DataSourceType, DocumentChunk, RetrievalHit, UserProfile
from enterprise_rag.rbac.policy import RBACEngine


def _reciprocal_rank_fusion(
    dense_ranks: dict[str, float],
    sparse_ranks: dict[str, float],
    k: int = 60,
) -> dict[str, float]:
    scores: dict[str, float] = {}
    for rank_dict in (dense_ranks, sparse_ranks):
        sorted_ids = sorted(rank_dict.items(), key=lambda x: x[1], reverse=True)
        for rank, (cid, _) in enumerate(sorted_ids):
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank + 1)
    return scores


class HybridRetriever:
    def __init__(
        self,
        settings: Settings,
        vector_store: VectorStore,
        bm25: BM25Index,
        chunk_registry: dict[str, DocumentChunk],
    ):
        self.settings = settings
        self.vector_store = vector_store
        self.bm25 = bm25
        self.chunk_registry = chunk_registry
        self.rbac = RBACEngine(settings.users_dir)

    def retrieve(
        self,
        query: str,
        source_types: list[DataSourceType] | None = None,
        top_k: int | None = None,
        user: UserProfile | None = None,
        access_filter: dict[str, Any] | None = None,
    ) -> list[RetrievalHit]:
        k = top_k or self.settings.top_k_retrieve
        st_values = [s.value for s in source_types] if source_types else None

        dense_hits = self.vector_store.query(
            query,
            n_results=k,
            source_types=st_values,
            access_filter=access_filter,
        )
        sparse_hits = self.bm25.search(query, top_k=k * 2)
        if user is not None:
            sparse_hits = [
                h
                for h in sparse_hits
                if (ch := self.bm25.get_chunk(h.chunk_id))
                and self.rbac.can_access_chunk(user, ch)
            ][:k]

        dense_map = {cid: score for cid, _, score, _ in dense_hits}
        sparse_map = {h.chunk_id: h.score for h in sparse_hits}
        fused = _reciprocal_rank_fusion(dense_map, sparse_map)

        alpha = self.settings.hybrid_alpha
        combined: dict[str, float] = {}
        all_ids = set(dense_map) | set(sparse_map) | set(fused)
        for cid in all_ids:
            d = dense_map.get(cid, 0.0)
            s = sparse_map.get(cid, 0.0)
            f = fused.get(cid, 0.0)
            combined[cid] = alpha * d + (1 - alpha) * s + 0.25 * f

        ranked = sorted(combined.items(), key=lambda x: x[1], reverse=True)[:k]
        results: list[RetrievalHit] = []
        for cid, score in ranked:
            chunk = self.chunk_registry.get(cid)
            if chunk is None:
                chunk = self.bm25.get_chunk(cid)
            if chunk is None:
                continue
            results.append(
                RetrievalHit(
                    chunk=chunk,
                    dense_score=dense_map.get(cid, 0.0),
                    sparse_score=sparse_map.get(cid, 0.0),
                    fused_score=score,
                )
            )
        return results
