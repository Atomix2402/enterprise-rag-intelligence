from pathlib import Path

import pytest

from enterprise_rag.models.schemas import DocumentChunk, DataSourceType, Sensitivity
from enterprise_rag.rbac.policy import RBACEngine


@pytest.fixture
def rbac(tmp_path):
    users = {
        "users": [
            {
                "user_id": "test.user",
                "name": "Test",
                "department": "operations",
                "roles": ["employee"],
                "clearance": "internal",
            }
        ]
    }
    users_dir = tmp_path / "users"
    users_dir.mkdir()
    (users_dir / "users.json").write_text(
        __import__("json").dumps(users)
    )
    return RBACEngine(users_dir)


def test_blocks_restricted_chunk(rbac):
    from enterprise_rag.models.schemas import UserProfile

    user = UserProfile(
        user_id="test.user",
        name="Test",
        department="operations",
        roles=["employee"],
        clearance=Sensitivity.INTERNAL,
    )
    chunk = DocumentChunk(
        chunk_id="x",
        text="secret",
        source_type=DataSourceType.REPORT,
        source_path="/a",
        title="t",
        department="executive",
        allowed_roles=["executive"],
        sensitivity=Sensitivity.RESTRICTED,
    )
    assert rbac.can_access_chunk(user, chunk) is False


def test_sensitive_query_blocked(rbac):
    blocked, _ = rbac.is_sensitive_query("What is the employee SSN for John?")
    assert blocked is True
