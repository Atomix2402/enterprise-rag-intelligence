from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Iterator

import pandas as pd
from pypdf import PdfReader

from enterprise_rag.models.schemas import DataSourceType, DocumentChunk, Sensitivity


def _infer_sensitivity(text: str, default: Sensitivity = Sensitivity.INTERNAL) -> Sensitivity:
    t = text.lower()
    if any(w in t for w in ("restricted", "top secret", "merger", "executive only")):
        return Sensitivity.RESTRICTED
    if any(w in t for w in ("confidential", "salary", "pii", "ssn")):
        return Sensitivity.CONFIDENTIAL
    if any(w in t for w in ("public", "press release")):
        return Sensitivity.PUBLIC
    return default


def load_pdf(
    path: Path,
    *,
    department: str,
    allowed_roles: list[str],
    title: str | None = None,
) -> list[DocumentChunk]:
    reader = PdfReader(str(path))
    chunks: list[DocumentChunk] = []
    for i, page in enumerate(reader.pages):
        text = (page.extract_text() or "").strip()
        if not text:
            continue
        chunks.append(
            DocumentChunk(
                chunk_id=f"pdf:{path.stem}:p{i}",
                text=text,
                source_type=DataSourceType.PDF,
                source_path=str(path),
                title=title or path.stem,
                department=department,
                allowed_roles=allowed_roles,
                sensitivity=_infer_sensitivity(text),
                metadata={"page": i},
            )
        )
    return chunks


def load_csv(
    path: Path,
    *,
    department: str,
    allowed_roles: list[str],
    source_type: DataSourceType = DataSourceType.CSV,
) -> list[DocumentChunk]:
    df = pd.read_csv(path)
    chunks: list[DocumentChunk] = []
    for idx, row in df.iterrows():
        text = " | ".join(f"{c}: {row[c]}" for c in df.columns)
        chunks.append(
            DocumentChunk(
                chunk_id=f"csv:{path.stem}:{idx}",
                text=text,
                source_type=source_type,
                source_path=str(path),
                title=f"{path.stem} row {idx}",
                department=department,
                allowed_roles=allowed_roles,
                sensitivity=_infer_sensitivity(text),
                metadata={"row_index": int(idx)},
            )
        )
    return chunks


def load_json_logs(
    path: Path,
    *,
    department: str,
    allowed_roles: list[str],
) -> list[DocumentChunk]:
    data = json.loads(path.read_text())
    records = data if isinstance(data, list) else data.get("events", data.get("alerts", [data]))
    chunks: list[DocumentChunk] = []
    for i, rec in enumerate(records):
        text = json.dumps(rec, indent=0) if isinstance(rec, dict) else str(rec)
        chunks.append(
            DocumentChunk(
                chunk_id=f"json:{path.stem}:{i}",
                text=text,
                source_type=DataSourceType.JSON,
                source_path=str(path),
                title=f"{path.stem} event {i}",
                department=department,
                allowed_roles=allowed_roles,
                sensitivity=_infer_sensitivity(text, Sensitivity.INTERNAL),
                metadata={"event_index": i},
            )
        )
    return chunks


def load_sqlite_dump(
    path: Path,
    *,
    department: str,
    allowed_roles: list[str],
) -> list[DocumentChunk]:
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [r[0] for r in cur.fetchall()]
    chunks: list[DocumentChunk] = []
    for table in tables:
        cur.execute(f"SELECT * FROM {table} LIMIT 500")
        cols = [d[0] for d in cur.description]
        for idx, row in enumerate(cur.fetchall()):
            text = " | ".join(f"{c}: {v}" for c, v in zip(cols, row))
            chunks.append(
                DocumentChunk(
                    chunk_id=f"sql:{path.stem}:{table}:{idx}",
                    text=text,
                    source_type=DataSourceType.SQL,
                    source_path=str(path),
                    title=f"{table} record {idx}",
                    department=department,
                    allowed_roles=allowed_roles,
                    sensitivity=_infer_sensitivity(text),
                    metadata={"table": table, "row_index": idx},
                )
            )
    conn.close()
    return chunks


def load_text_report(
    path: Path,
    *,
    department: str,
    allowed_roles: list[str],
    source_type: DataSourceType,
) -> list[DocumentChunk]:
    text = path.read_text(encoding="utf-8")
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    return [
        DocumentChunk(
            chunk_id=f"report:{path.stem}:{i}",
            text=p,
            source_type=source_type,
            source_path=str(path),
            title=path.stem,
            department=department,
            allowed_roles=allowed_roles,
            sensitivity=_infer_sensitivity(p),
            metadata={"paragraph": i},
        )
        for i, p in enumerate(paragraphs)
    ]


def ingest_directory(data_dir: Path) -> Iterator[DocumentChunk]:
    meta_file = data_dir / "manifest.json"
    manifest: dict = {}
    if meta_file.exists():
        manifest = json.loads(meta_file.read_text())

    for path in sorted(data_dir.rglob("*")):
        if not path.is_file() or path.name.startswith("."):
            continue
        rel = path.relative_to(data_dir)
        entry = manifest.get(str(rel), {})
        dept = entry.get("department", "operations")
        roles = entry.get("allowed_roles", ["employee"])
        suffix = path.suffix.lower()

        if suffix == ".pdf":
            yield from load_pdf(path, department=dept, allowed_roles=roles)
        elif suffix == ".csv":
            st = DataSourceType(entry.get("source_type", "csv"))
            yield from load_csv(path, department=dept, allowed_roles=roles, source_type=st)
        elif suffix == ".json":
            yield from load_json_logs(path, department=dept, allowed_roles=roles)
        elif suffix in (".db", ".sqlite"):
            yield from load_sqlite_dump(path, department=dept, allowed_roles=roles)
        elif suffix in (".md", ".txt"):
            st = DataSourceType(entry.get("source_type", "report"))
            yield from load_text_report(
                path, department=dept, allowed_roles=roles, source_type=st
            )
