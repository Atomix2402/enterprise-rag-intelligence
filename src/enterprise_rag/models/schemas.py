from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class DataSourceType(str, Enum):
    PDF = "pdf"
    CSV = "csv"
    SQL = "sql"
    JSON = "json"
    REPORT = "report"
    COMPLIANCE = "compliance"
    OPERATIONAL = "operational"


class Sensitivity(str, Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


class DocumentChunk(BaseModel):
    chunk_id: str
    text: str
    source_type: DataSourceType
    source_path: str
    title: str
    department: str
    allowed_roles: list[str]
    sensitivity: Sensitivity
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievalHit(BaseModel):
    chunk: DocumentChunk
    dense_score: float = 0.0
    sparse_score: float = 0.0
    fused_score: float = 0.0
    rerank_score: float | None = None


class Citation(BaseModel):
    chunk_id: str
    source_path: str
    source_type: DataSourceType
    title: str
    excerpt: str
    confidence: float


class RetrievalTrace(BaseModel):
    query: str
    routed_sources: list[DataSourceType]
    intent: str
    hits_considered: int
    hits_after_rbac: int
    hits_after_rerank: int
    latency_ms: float
    query_rewritten: bool = False
    retrieval_passes: int = 1


class QueryRequest(BaseModel):
    question: str
    user_id: str
    top_k: int | None = None
    # auto = detect explain keywords; explain = full concept breakdown; answer = short reply
    mode: str = "auto"


class QueryResponse(BaseModel):
    answer: str
    citations: list[Citation]
    confidence: float
    faithfulness: float = 0.0
    explain_mode: bool = False
    llm_provider: str = "extractive"
    blocked: bool = False
    block_reason: str | None = None
    trace: RetrievalTrace


class UserProfile(BaseModel):
    user_id: str
    name: str
    department: str
    roles: list[str]
    clearance: Sensitivity
