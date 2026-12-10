"""Unit tests for OpsCopilot SQLite KB, draft artifacts, and HITL gate."""

from __future__ import annotations

from pathlib import Path

import pytest

from opscopilot.tools import (
    draft_action_artifact,
    execute_approved_action,
    query_knowledge_base,
)


@pytest.fixture(autouse=True)
def isolated_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPSCOPILOT_DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("OPSCOPILOT_ARTIFACTS_DIR", str(tmp_path / "artifacts"))


def test_query_knowledge_base_returns_seeded_runbook() -> None:
    res = query_knowledge_base("latency")
    assert res["status"] == "ok"
    assert res["data"]["count"] >= 1
    assert any("Latency" in m["title"] for m in res["data"]["matches"])


def test_query_knowledge_base_rejects_empty_query() -> None:
    res = query_knowledge_base("   ")
    assert res["status"] == "error"


def test_query_knowledge_base_sql_injection_safe() -> None:
    res = query_knowledge_base("'; DROP TABLE knowledge_docs; --")
    assert res["status"] == "ok"
    assert res["data"]["count"] == 0
    # Table must still be intact
    verify = query_knowledge_base("Cloud Run")
    assert verify["data"]["count"] >= 1


def test_draft_and_hitl_gate_lifecycle() -> None:
    draft = draft_action_artifact(
        title="Investigate Postgres Pool Saturation",
        body="Check active connections and slow query logs per runbook.",
        kind="ticket",
    )
    assert draft["status"] == "ok"
    action_id = draft["data"]["action_id"]
    assert Path(draft["data"]["artifact_path"]).exists()

    # Must block when approved=False
    blocked = execute_approved_action(action_id=action_id, approved=False)
    assert blocked["status"] == "error"
    assert "Human-in-the-Loop" in blocked["error"]

    # Must succeed when approved=True
    executed = execute_approved_action(
        action_id=action_id,
        approved=True,
        reviewer_note="Approved by on-call lead",
    )
    assert executed["status"] == "ok"
    assert executed["data"]["status"] == "executed"

    # Must prevent double execution (idempotency guard)
    duplicate = execute_approved_action(action_id=action_id, approved=True)
    assert duplicate["status"] == "error"
    assert "idempotency" in duplicate["error"]


def test_draft_rejects_invalid_kind() -> None:
    res = draft_action_artifact(title="Test", body="Body", kind="delete_prod_db")
    assert res["status"] == "error"
    assert "Invalid kind" in res["error"]


def test_execute_missing_action_id() -> None:
    res = execute_approved_action(action_id="act-doesnotexist", approved=True)
    assert res["status"] == "error"
    assert "not found" in res["error"]
