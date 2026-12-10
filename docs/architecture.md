# OpsCopilot — Architecture & Design

> **Status:** Approved & Implemented (Tier 3 v0.1.0)
> **Track:** Tier 3 — MCP Integration, Artifacts, Human-in-the-Loop (HITL), Persistent Sessions & `adk eval`
> **Runtime:** Python 3.14 (`google-adk`, `aiosqlite`, `mcp`, `pydantic`, `pytest`, `ruff`)

---

## 1. Scope & Goal

Answer operational questions grounded in a local SQLite knowledge base / docs (with optional MCP server connection), draft structured action proposals (e.g., support ticket or incident update) as Markdown Artifacts, and enforce a **Human-in-the-Loop (HITL)** confirmation gate before any state-mutating action is committed.

---

## 2. Agent & Tool Topology

```text
User Request
 └── opscopilot_agent (LlmAgent)
       ├── query_knowledge_base(query: str)          [Read-only SQLite/FTS]
       ├── draft_action_artifact(title, body, kind)  [Generates Markdown draft]
       └── execute_approved_action(action_id, approved: bool) [HITL Gate]
```

- **Human-in-the-Loop (HITL) Rule:** `execute_approved_action` **must** refuse execution unless `approved=True` is explicitly confirmed by the user after reviewing the drafted proposal.
- **Persistent Sessions:** Uses ADK `DatabaseSessionService` (`sqlite+aiosqlite` / `aiosqlite`) for multi-turn memory across runs.
- **MCP Integration:** Includes an optional `McpToolset` / stdio MCP helper configuration so local filesystem or SQLite MCP servers can be attached cleanly.

---

## 3. Testing & Evaluation Plan

- **Unit Tests (`pytest`):** Test knowledge base search, draft artifact generation, and HITL gate (rejects when `approved=False`, commits to SQLite when `approved=True`).
- **Linting (`ruff`):** Enforce clean formatting and strict type hints.
- **Golden Eval (`adk eval`):** Add a starter `.evalset.json` covering read-only lookup and HITL refusal/approval behavior.
