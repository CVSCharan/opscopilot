"""SQLite persistence layer for OpsCopilot (KB, action drafts, and audit log)."""

from __future__ import annotations

import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

DEFAULT_DB_PATH = Path("./data/opscopilot.db")

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS knowledge_docs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    content TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS action_drafts (
    action_id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    artifact_path TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pending', 'executed', 'rejected')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    executed_at TEXT
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action_id TEXT NOT NULL,
    event TEXT NOT NULL,
    reviewer_note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (action_id) REFERENCES action_drafts(action_id)
);
"""

_SEED_DOCS = [
    (
        "runbook-db-latency",
        "Database Latency Triage Runbook",
        "runbook",
        (
            "When p95 API latency spikes >500ms: (1) Check Postgres active connections and lock "
            "waits; (2) Inspect slow query logs for missing indexes or N+1 queries; (3) Verify "
            "connection pool saturation before scaling replicas."
        ),
    ),
    (
        "policy-hitl-changes",
        "Production Change & Ticket Escalation Policy",
        "policy",
        (
            "All production configuration changes, customer emails, and P1 incident tickets "
            "require a drafted proposal and explicit Human-in-the-Loop (HITL) approval "
            "before execution."
        ),
    ),
    (
        "oncall-deploy-rollback",
        "Cloud Run Rollback Procedure",
        "runbook",
        (
            "If error rate exceeds 2% after a Cloud Run revision rollout: route 100% traffic back "
            "to the previous healthy revision, capture trace logs, and open a post-incident ticket."
        ),
    ),
]


def get_db_path() -> Path:
    """Resolve the configured SQLite database path."""
    raw = os.getenv("OPSCOPILOT_DB_PATH", "").strip()
    return Path(raw).expanduser() if raw else DEFAULT_DB_PATH


@contextmanager
def get_connection(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Open a WAL-enabled SQLite connection and ensure schema + seed data exist."""
    target = db_path or get_db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target, timeout=10.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        conn.executescript(_SCHEMA_SQL)
        conn.executemany(
            """
            INSERT OR IGNORE INTO knowledge_docs (slug, title, category, content)
            VALUES (?, ?, ?, ?)
            """,
            _SEED_DOCS,
        )
        conn.commit()
        yield conn
    finally:
        conn.close()
