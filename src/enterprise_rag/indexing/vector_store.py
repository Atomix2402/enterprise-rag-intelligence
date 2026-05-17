from __future__ import annotations

from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer

from enterprise_rag.config import Settings
from enterprise_rag.models.schemas import DocumentChunk


class VectorStore:
    def __init__(self, settings: Settings):
        self.settings = settings
        settings.chroma_persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(
            path=str(settings.chroma_persist_dir),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=settings.collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        self._embedder = SentenceTransformer(settings.embedding_model)

    def embed(self, texts: list[str]) -> list[list[float]]:
        return self._embedder.encode(texts, normalize_embeddings=True).tolist()

    def upsert(self, chunks: list[DocumentChunk]) -> int:
        if not chunks:
            return 0
        ids = [c.chunk_id for c in chunks]
        documents = [c.text for c in chunks]
        embeddings = self.embed(documents)
        metadatas: list[dict[str, Any]] = []
        for c in chunks:
            metadatas.append(
                {
                    "source_type": c.source_type.value,
                    "source_path": c.source_path,
                    "title": c.title,
                    "department": c.department,
                    "allowed_roles": ",".join(c.allowed_roles),
                    "sensitivity": c.sensitivity.value,
                    **{k: str(v) for k, v in c.metadata.items()},
                }
            )
        self._collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        return len(chunks)

    def query(
        self,
        query_text: str,
        n_results: int,
        source_types: list[str] | None = None,
        access_filter: dict[str, Any] | None = None,
    ) -> list[tuple[str, str, float, dict[str, Any]]]:
        embedding = self.embed([query_text])[0]
        clauses: list[dict[str, Any]] = []
        if source_types:
            clauses.append({"source_type": {"$in": source_types}})
        if access_filter:
            clauses.append(access_filter)
        where: dict[str, Any] | None = None
        if len(clauses) == 1:
            where = clauses[0]
        elif len(clauses) > 1:
            where = {"$and": clauses}
        result = self._collection.query(
            query_embeddings=[embedding],
            n_results=n_results,
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        hits: list[tuple[str, str, float, dict[str, Any]]] = []
        if not result["ids"] or not result["ids"][0]:
            return hits
        for i, cid in enumerate(result["ids"][0]):
            dist = result["distances"][0][i] if result["distances"] else 0.0
            score = 1.0 - dist  # cosine distance -> similarity
            hits.append(
                (
                    cid,
                    result["documents"][0][i],
                    score,
                    result["metadatas"][0][i],
                )
            )
        return hits

    def count(self) -> int:
        return self._collection.count()

    def reset(self) -> None:
        self._client.delete_collection(self.settings.collection_name)
        self._collection = self._client.get_or_create_collection(
            name=self.settings.collection_name,
            metadata={"hnsw:space": "cosine"},
        )
