from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from enterprise_rag.models.schemas import (
    DocumentChunk,
    Sensitivity,
    UserProfile,
)


CLEARANCE_ORDER = [
    Sensitivity.PUBLIC,
    Sensitivity.INTERNAL,
    Sensitivity.CONFIDENTIAL,
    Sensitivity.RESTRICTED,
]

SENSITIVE_PATTERNS = (
    "ssn",
    "social security",
    "salary",
    "password",
    "api key",
    "secret key",
    "credit card",
    "patient diagnosis",
    "merger acquisition",
)


class RBACEngine:
    """Role- and clearance-based access control at retrieval time."""

    def __init__(self, users_dir: Path):
        self._users: dict[str, UserProfile] = {}
        users_file = users_dir / "users.json"
        if users_file.exists():
            raw = json.loads(users_file.read_text())
            for u in raw["users"]:
                self._users[u["user_id"]] = UserProfile(**u)

    def get_user(self, user_id: str) -> UserProfile | None:
        return self._users.get(user_id)

    def _clearance_level(self, clearance: Sensitivity) -> int:
        return CLEARANCE_ORDER.index(clearance)

    def can_access_chunk(self, user: UserProfile, chunk: DocumentChunk) -> bool:
        if self._clearance_level(user.clearance) < self._clearance_level(chunk.sensitivity):
            return False
        if not any(role in chunk.allowed_roles for role in user.roles):
            return False
        if chunk.department not in ("*", "all") and user.department not in (
            chunk.department,
            "executive",
            "security",
        ):
            if chunk.department != user.department:
                return False
        return True

    def filter_chunks(
        self, user: UserProfile, chunks: list[DocumentChunk]
    ) -> list[DocumentChunk]:
        return [c for c in chunks if self.can_access_chunk(user, c)]

    def is_sensitive_query(self, question: str) -> tuple[bool, str | None]:
        q = question.lower()
        for pat in SENSITIVE_PATTERNS:
            if pat in q:
                return True, f"Query targets restricted topic: '{pat}'"
        return False, None

    def authorize_user(self, user_id: str) -> tuple[UserProfile | None, str | None]:
        user = self.get_user(user_id)
        if user is None:
            return None, f"Unknown user_id: {user_id}"
        return user, None

    def allowed_sensitivities(self, user: UserProfile) -> list[str]:
        level = self._clearance_level(user.clearance)
        return [s.value for s in CLEARANCE_ORDER[: level + 1]]

    def chroma_access_filter(self, user: UserProfile) -> dict[str, Any]:
        """Build a Chroma metadata filter for this user."""
        sens = self.allowed_sensitivities(user)
        if user.department in ("executive", "security") or "executive" in user.roles:
            return {"sensitivity": {"$in": sens}}
        return {
            "$and": [
                {"sensitivity": {"$in": sens}},
                {"department": {"$in": [user.department, "executive"]}},
            ]
        }
