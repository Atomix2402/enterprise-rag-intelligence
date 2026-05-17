from __future__ import annotations

from sentence_transformers import CrossEncoder

from enterprise_rag.config import Settings
from enterprise_rag.models.schemas import RetrievalHit


class CrossEncoderReranker:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._model = CrossEncoder(settings.reranker_model)

    def rerank(self, query: str, hits: list[RetrievalHit], top_k: int | None = None) -> list[RetrievalHit]:
        if not hits:
            return []
        k = top_k or self.settings.top_k_rerank
        pairs = [(query, h.chunk.text) for h in hits]
        scores = self._model.predict(pairs)
        for hit, score in zip(hits, scores):
            hit.rerank_score = float(score)
        return sorted(hits, key=lambda h: h.rerank_score or 0.0, reverse=True)[:k]
