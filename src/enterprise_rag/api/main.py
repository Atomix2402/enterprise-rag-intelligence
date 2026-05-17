from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from enterprise_rag.config import get_settings
from enterprise_rag.models.schemas import QueryRequest, QueryResponse
from enterprise_rag.pipeline.orchestrator import EnterpriseRAGPipeline

pipeline: EnterpriseRAGPipeline | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global pipeline
    settings = get_settings()
    pipeline = EnterpriseRAGPipeline(settings)
    if settings.data_dir.exists() and pipeline.vector_store.count() == 0:
        pipeline.ingest(settings.data_dir)
    yield


app = FastAPI(
    title="Enterprise RAG Intelligence API",
    description="Secure multi-silo RAG with RBAC, hybrid retrieval, and citations",
    version="1.0.0",
    lifespan=lifespan,
)


class IngestRequest(BaseModel):
    data_dir: str | None = None
    reset: bool = False


@app.get("/health")
def health():
    settings = get_settings()
    count = pipeline.vector_store.count() if pipeline else 0
    return {"status": "ok", "indexed_chunks": count, "data_dir": str(settings.data_dir)}


@app.post("/ingest")
def ingest(req: IngestRequest):
    if pipeline is None:
        raise HTTPException(503, "Pipeline not initialized")
    path = Path(req.data_dir) if req.data_dir else None
    n = pipeline.ingest(path, reset=req.reset)
    return {"ingested_chunks": n}


@app.post("/query", response_model=QueryResponse)
def query(req: QueryRequest):
    if pipeline is None:
        raise HTTPException(503, "Pipeline not initialized")
    return pipeline.query(req)


@app.get("/users")
def list_users():
    settings = get_settings()
    users_file = settings.users_dir / "users.json"
    if not users_file.exists():
        return {"users": []}
    import json

    return json.loads(users_file.read_text())
