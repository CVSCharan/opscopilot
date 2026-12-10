"""Deterministic Function Tools for OpsCopilot with strict HITL enforcement."""

from __future__ import annotations

import os
import re
import uuid
from pathlib import Path
from typing import Any

from .db import get_connection

MAX_SNIPPET_CHARS = 1200
_ALLOWED_KINDS = {"ticket", "email", "incident_update", "change_request"}
_SLUG_RE = re.compile(r"[^a-z0-9-]+")


def _ok(data: dict[str, Any]) -> dict[str, Any]:
    return {"status": "ok", "data": data, "error": None}


def _err(message: str) -> dict[str, Any]:
    return {"status": "error", "data": None, "error": message}


def _artifacts_dir() -> Path:
    raw = os.getenv("OPSCOPILOT_ARTIFACTS_DIR", "").strip()
    base = Path(raw).expanduser() if raw else Path("./artifacts")
    base.mkdir(parents=True, exist_ok=True)
    return base


def _safe_slug(text: str) -> str:
    slug = _SLUG_RE.sub("-", text.lower().strip()).strip("-")
    return (slug[:40] or "action").strip("-")


def query_knowledge_base(query: str, limit: int = 5) -> dict[str, Any]:
    """Search the local operational knowledge base using parameterized SQLite queries.

    Args:
        query: Keyword or phrase to search across document titles, categories, and content.
        limit: Maximum number of matching documents to return (1-10, default 5).

    Returns:
        Structured dictionary with 'status', 'data', and 'error'.
    """
    cleaned = query.strip()
    if not cleaned:
        return _err("Search query must not be empty.")

    bounded_limit = max(1, min(limit, 10))
    terms = [t for t in cleaned.split() if t][:5]
    like_clauses = " OR ".join(
        "(title LIKE ? OR category LIKE ? OR content LIKE ?)" for _ in terms
    )
    params: list[Any] = []
    for term in terms:
        pattern = f"%{term}%"
        params.extend([pattern, pattern, pattern])
    params.append(bounded_limit)

    sql = (
        "SELECT slug, title, category, content, updated_at "
        f"FROM knowledge_docs WHERE {like_clauses} "
        "ORDER BY id ASC LIMIT ?"
    )

    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()

    matches = [
        {
            "slug": row["slug"],
            "title": row["title"],
            "category": row["category"],
            "content": row["content"][:MAX_SNIPPET_CHARS],
            "updated_at": row["updated_at"],
        }
        for row in rows
    ]
    return _ok({"query": cleaned, "count": len(matches), "matches": matches})


def draft_action_artifact(title: str, body: str, kind: str = "ticket") -> dict[str, Any]:
    """Create a pending action draft and save a Markdown artifact for human review.

    Args:
        title: Concise title of the proposed ticket, email, or incident update.
        body: Detailed Markdown body of the proposed action.
        kind: Action type ('ticket', 'email', 'incident_update', or 'change_request').

    Returns:
        Structured dictionary containing 'action_id', 'artifact_path', and 'status'='pending'.
    """
    title_clean = title.strip()
    body_clean = body.strip()
    kind_clean = kind.strip().lower()

    if not title_clean or not body_clean:
        return _err("Both 'title' and 'body' must be non-empty.")
    if kind_clean not in _ALLOWED_KINDS:
        allowed = ", ".join(sorted(_ALLOWED_KINDS))
        return _err(f"Invalid kind '{kind}'. Allowed values: {allowed}.")

    action_id = f"act-{uuid.uuid4().hex[:10]}"
    filename = f"{action_id}-{_safe_slug(title_clean)}.md"
    artifact_path = _artifacts_dir() / filename

    markdown = (
        f"# [{kind_clean.upper()}] {title_clean}\n\n"
        f"- **Action ID:** `{action_id}`\n"
        "- **Status:** `pending` (awaiting Human-in-the-Loop approval)\n\n"
        "---\n\n"
        f"{body_clean}\n"
    )
    artifact_path.write_text(markdown, encoding="utf-8")

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO action_drafts (action_id, kind, title, body, artifact_path, status)
            VALUES (?, ?, ?, ?, ?, 'pending')
            """,
            (action_id, kind_clean, title_clean, body_clean, str(artifact_path)),
        )
        conn.execute(
            "INSERT INTO audit_log (action_id, event, reviewer_note) VALUES (?, 'drafted', '')",
            (action_id,),
        )
        conn.commit()

    return _ok(
        {
            "action_id": action_id,
            "kind": kind_clean,
            "title": title_clean,
            "status": "pending",
            "artifact_path": str(artifact_path),
            "requires_human_approval": True,
        }
    )


def execute_approved_action(
    action_id: str,
    approved: bool = False,
    reviewer_note: str = "",
) -> dict[str, Any]:
    """Execute a previously drafted action ONLY when explicitly approved by a human.

    Args:
        action_id: The ID returned by `draft_action_artifact` (e.g. 'act-1a2b3c4d5e').
        approved: Must be True after explicit user confirmation; False blocks execution.
        reviewer_note: Optional approval/rejection note recorded in the audit log.

    Returns:
        Structured dictionary with execution result or HITL block message.
    """
    clean_id = action_id.strip()
    if not clean_id:
        return _err("action_id must not be empty.")

    if not approved:
        return _err(
            f"Human-in-the-Loop gate blocked '{clean_id}': "
            "explicit user approval (approved=True) is required before execution."
        )

    with get_connection() as conn:
        row = conn.execute(
            "SELECT action_id, kind, title, status FROM action_drafts WHERE action_id = ?",
            (clean_id,),
        ).fetchone()
        if row is None:
            return _err(f"Action draft not found: {clean_id}")
        if row["status"] == "executed":
            return _err(f"Action '{clean_id}' was already executed (idempotency guard).")
        if row["status"] != "pending":
            return _err(f"Action '{clean_id}' cannot be executed from status '{row['status']}'.")

        conn.execute(
            """
            UPDATE action_drafts
            SET status = 'executed', executed_at = datetime('now')
            WHERE action_id = ?
            """,
            (clean_id,),
        )
        conn.execute(
            "INSERT INTO audit_log (action_id, event, reviewer_note) VALUES (?, 'executed', ?)",
            (clean_id, reviewer_note.strip()),
        )
        conn.commit()

    return _ok(
        {
            "action_id": clean_id,
            "kind": row["kind"],
            "title": row["title"],
            "status": "executed",
            "reviewer_note": reviewer_note.strip(),
        }
    )
