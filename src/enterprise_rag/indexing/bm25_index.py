from __future__ import annotations

import re
from dataclasses import dataclass

from rank_bm25 import BM25Okapi

from enterprise_rag.models.schemas import DocumentChunk


def _tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


@dataclass
class BM25Hit:
    chunk_id: str
    score: float


class BM25Index:
    def __init__(self):
        self._chunks: list[DocumentChunk] = []
        self._bm25: BM25Okapi | None = None
        self._id_to_idx: dict[str, int] = {}

    def build(self, chunks: list[DocumentChunk]) -> None:
        self._chunks = chunks
        corpus = [_tokenize(c.text) for c in chunks]
        self._bm25 = BM25Okapi(corpus)
        self._id_to_idx = {c.chunk_id: i for i, c in enumerate(chunks)}

    def search(self, query: str, top_k: int) -> list[BM25Hit]:
        if not self._bm25 or not self._chunks:
            return []
        scores = self._bm25.get_scores(_tokenize(query))
        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:top_k]
        return [
            BM25Hit(chunk_id=self._chunks[i].chunk_id, score=float(s))
            for i, s in ranked
            if s > 0
        ]

    def get_chunk(self, chunk_id: str) -> DocumentChunk | None:
        idx = self._id_to_idx.get(chunk_id)
        if idx is None:
            return None
        return self._chunks[idx]

    @property
    def chunks(self) -> list[DocumentChunk]:
        return self._chunks
