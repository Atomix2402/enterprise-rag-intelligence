from __future__ import annotations

import re

from enterprise_rag.models.schemas import DataSourceType


INTENT_PATTERNS: dict[str, list[tuple[re.Pattern[str], list[DataSourceType]]]] = {
    "compliance_audit": [
        (re.compile(r"\b(compliance|gdpr|sox|audit|regulation|policy violation)\b", re.I), [DataSourceType.COMPLIANCE, DataSourceType.JSON]),
    ],
    "security_incident": [
        (re.compile(r"\b(alert|incident|breach|intrusion|log|siem|threat)\b", re.I), [DataSourceType.JSON, DataSourceType.REPORT]),
    ],
    "financial_ops": [
        (re.compile(r"\b(revenue|budget|invoice|sales|kpi|forecast)\b", re.I), [DataSourceType.CSV, DataSourceType.SQL, DataSourceType.OPERATIONAL]),
    ],
    "hr_policy": [
        (re.compile(r"\b(employee|leave|benefits|onboarding|hr)\b", re.I), [DataSourceType.PDF, DataSourceType.COMPLIANCE]),
    ],
    "technical": [
        (re.compile(r"\b(api|deployment|architecture|latency|outage|system)\b", re.I), [DataSourceType.REPORT, DataSourceType.JSON, DataSourceType.SQL]),
    ],
}


class QueryRouter:
    """Route queries to relevant data source types."""

    def route(self, question: str) -> tuple[str, list[DataSourceType]]:
        matched: list[DataSourceType] = []
        intent = "general_enterprise"

        for name, patterns in INTENT_PATTERNS.items():
            for pattern, sources in patterns:
                if pattern.search(question):
                    intent = name
                    matched.extend(sources)

        if not matched:
            return intent, list(DataSourceType)

        # dedupe preserving order
        seen: set[DataSourceType] = set()
        unique: list[DataSourceType] = []
        for s in matched:
            if s not in seen:
                seen.add(s)
                unique.append(s)
        return intent, unique
