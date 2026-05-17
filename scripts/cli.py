#!/usr/bin/env python3
"""CLI for Enterprise RAG Intelligence."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from enterprise_rag.config import get_settings
from enterprise_rag.models.schemas import QueryRequest
from enterprise_rag.pipeline.orchestrator import EnterpriseRAGPipeline

app = typer.Typer(help="Enterprise RAG Intelligence CLI")
console = Console()


@app.command()
def generate_data():
    """Create synthetic enterprise datasets."""
    import subprocess

    subprocess.run([sys.executable, str(ROOT / "scripts" / "generate_synthetic_data.py")], check=True)


@app.command()
def ingest(reset: bool = typer.Option(False, help="Reset vector index before ingest")):
    """Ingest all data from data/synthetic."""
    pipeline = EnterpriseRAGPipeline()
    n = pipeline.ingest(reset=reset)
    console.print(f"[green]Ingested {n} chunks[/green]")


@app.command()
def ask(
    question: str,
    user: str = typer.Option("dave.ops", help="user_id from data/users/users.json"),
    explain: bool = typer.Option(
        False,
        "--explain",
        "-e",
        help="Explain concepts, why it works, and comparison to naive RAG",
    ),
    mode: str = typer.Option(
        "auto",
        "--mode",
        "-m",
        help="Response mode: auto | explain | answer",
    ),
):
    """Query the enterprise assistant."""
    pipeline = EnterpriseRAGPipeline()
    if pipeline.vector_store.count() == 0:
        console.print("[yellow]Index empty — running ingest...[/yellow]")
        pipeline.ingest()
    query_mode = "explain" if explain else mode
    resp = pipeline.query(
        QueryRequest(question=question, user_id=user, mode=query_mode)
    )
    if resp.blocked:
        console.print(Panel(resp.answer, title="Blocked", border_style="red"))
        if resp.block_reason:
            console.print(f"Reason: {resp.block_reason}")
        return
    title = f"Answer (confidence: {resp.confidence:.2f}, faithfulness: {resp.faithfulness:.2f})"
    if resp.explain_mode:
        title += " [explain]"
    title += f" via {resp.llm_provider}"
    console.print(Panel(resp.answer, title=title))
    if resp.citations:
        table = Table("#", "Source", "Type", "Confidence")
        for i, c in enumerate(resp.citations, 1):
            table.add_row(str(i), c.title, c.source_type.value, f"{c.confidence:.2f}")
        console.print(table)
    trace = resp.trace
    console.print(
        f"\n[dim]Intent: {trace.intent} | Sources: {[s.value for s in trace.routed_sources]} | "
        f"RBAC: {trace.hits_after_rbac}/{trace.hits_considered} | "
        f"Latency: {trace.latency_ms:.0f}ms[/dim]"
    )


@app.command()
def serve(host: str = "0.0.0.0", port: int = 8000):
    """Start FastAPI server."""
    import uvicorn

    uvicorn.run("enterprise_rag.api.main:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    app()
