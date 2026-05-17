from __future__ import annotations

import hashlib

from enterprise_rag.config import Settings
from enterprise_rag.models.schemas import DocumentChunk


def _split_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    if len(text) <= chunk_size:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
        if start >= len(text):
            break
    return chunks


def _contextualize(ch: DocumentChunk) -> str:
    """Prepend document metadata to chunk text before embedding."""
    header = (
        f"[{ch.source_type.value}] {ch.title} | "
        f"dept={ch.department} | sensitivity={ch.sensitivity.value}\n"
    )
    return header + ch.text


def refine_chunks(
    raw_chunks: list[DocumentChunk], settings: Settings
) -> list[DocumentChunk]:
    """Split oversized chunks while preserving ACL metadata."""
    refined: list[DocumentChunk] = []
    for ch in raw_chunks:
        enriched = _contextualize(ch)
        parts = _split_text(enriched, settings.chunk_size, settings.chunk_overlap)
        for i, part in enumerate(parts):
            sub_id = f"{ch.chunk_id}#{i}"
            refined.append(
                DocumentChunk(
                    chunk_id=sub_id,
                    text=part,
                    source_type=ch.source_type,
                    source_path=ch.source_path,
                    title=ch.title,
                    department=ch.department,
                    allowed_roles=ch.allowed_roles,
                    sensitivity=ch.sensitivity,
                    metadata={**ch.metadata, "sub_chunk": i},
                )
            )
    return refined


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]
