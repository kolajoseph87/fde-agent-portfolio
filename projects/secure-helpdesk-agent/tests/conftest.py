import hashlib

import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.config import Settings

AGENT_KEY = "test-agent-key-0123456789abcdef"
APPROVER_KEY = "test-approver-key-0123456789abcdef"
APPROVER2_KEY = "test-approver2-key-0123456789abcdef"


def _h(k: str) -> str:
    return hashlib.sha256(k.encode()).hexdigest()


@pytest.fixture
def settings(tmp_path):
    return Settings(
        env="test",
        llm_provider="mock",
        api_key_hashes={_h(AGENT_KEY): "agent", _h(APPROVER_KEY): "approver", _h(APPROVER2_KEY): "approver"},
        audit_path=str(tmp_path / "audit.jsonl"),
        rate_limit_per_min=1000,
    )


@pytest.fixture
def client(settings):
    return TestClient(create_app(settings))


def auth(key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {key}"}
