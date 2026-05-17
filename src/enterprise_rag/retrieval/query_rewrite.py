from __future__ import annotations

import re

EXPANSIONS: dict[str, list[str]] = {
    r"\blatency\b": ["p99", "response time", "performance"],
    r"\bmerger\b": ["acquisition", "atlas", "novatech"],
    r"\balert\b": ["incident", "severity", "siem"],
    r"\brevenue\b": ["sales", "usd", "quarter"],
    r"\bleave\b": ["pto", "vacation", "annual leave"],
    r"\bdeploy": ["release", "version", "rollout"],
}


def rewrite_query(query: str) -> str:
    extra: list[str] = []
    for pattern, terms in EXPANSIONS.items():
        if re.search(pattern, query, re.I):
            extra.extend(terms)
    if not extra:
        return query
    return query + " " + " ".join(extra[:6])
