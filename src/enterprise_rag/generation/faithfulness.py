from __future__ import annotations

import re

from enterprise_rag.models.schemas import Citation


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]{4,}", text.lower())}


def faithfulness_score(answer: str, citations: list[Citation]) -> float:
    """Lexical overlap between the answer and cited excerpts (0–1)."""
    if not answer.strip() or not citations:
        return 0.0
    answer_toks = _tokens(answer)
    if not answer_toks:
        return 0.0
    context_toks: set[str] = set()
    for c in citations:
        context_toks |= _tokens(c.excerpt)
    if not context_toks:
        return 0.0
    supported = len(answer_toks & context_toks) / len(answer_toks)
    return round(min(1.0, supported), 3)
