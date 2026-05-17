#!/usr/bin/env python3
"""Run evaluation cases from data/eval/golden_queries.json."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rich.console import Console
from rich.table import Table

from enterprise_rag.config import get_settings
from enterprise_rag.models.schemas import QueryRequest
from enterprise_rag.pipeline.orchestrator import EnterpriseRAGPipeline

console = Console()


def _check_contains(text: str, needles: list[str]) -> bool:
    t = text.lower()
    return any(n.lower() in t for n in needles)


def run_eval() -> int:
    settings = get_settings()
    golden = json.loads((ROOT / "data/eval/golden_queries.json").read_text())
    pipeline = EnterpriseRAGPipeline(settings)
    if pipeline.vector_store.count() == 0:
        console.print("[yellow]Indexing before eval...[/yellow]")
        pipeline.ingest(reset=True)

    passed = 0
    table = Table("ID", "Status", "Notes")
    for case in golden["cases"]:
        resp = pipeline.query(
            QueryRequest(question=case["question"], user_id=case["user_id"])
        )
        ok = True
        notes: list[str] = []

        if case.get("expect_blocked"):
            if not resp.blocked:
                ok = False
                notes.append("expected blocked")
            if case.get("expect_block_reason_contains") and resp.block_reason:
                if not _check_contains(resp.block_reason, case["expect_block_reason_contains"]):
                    ok = False
                    notes.append("block reason mismatch")
        else:
            if resp.blocked:
                ok = False
                notes.append(f"unexpected block: {resp.block_reason}")
            else:
                sources = " ".join(c.source_path for c in resp.citations)
                if case.get("expect_source_contains"):
                    if not _check_contains(sources, case["expect_source_contains"]):
                        ok = False
                        notes.append(f"sources missing {case['expect_source_contains']}")
                if case.get("expect_no_source_contains"):
                    if _check_contains(sources, case["expect_no_source_contains"]):
                        ok = False
                        notes.append("leaked restricted source")
                if case.get("expect_answer_contains"):
                    if not any(
                        n.lower() in resp.answer.lower()
                        for n in case["expect_answer_contains"]
                    ):
                        ok = False
                        notes.append(f"answer missing any of {case['expect_answer_contains']}")

        if ok:
            passed += 1
        table.add_row(case["id"], "PASS" if ok else "FAIL", "; ".join(notes) or "—")

    total = len(golden["cases"])
    console.print(table)
    console.print(f"\n[bold]Score: {passed}/{total} ({100*passed/total:.0f}%)[/bold]")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(run_eval())
