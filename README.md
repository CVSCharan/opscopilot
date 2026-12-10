# OpsCopilot — MCP-Connected Knowledge & Action Agent

> **Track:** Track A — Learning Tier 3 (Google ADK · Python)
> **Status:** Implemented & Unit-Tested (`v0.1.0`)

OpsCopilot is a production-grade Tier 3 Google ADK (`google-adk`) Python agent that grounds operational answers in a WAL-mode SQLite knowledge base (with optional stdio MCP toolset integration), drafts action proposals as Markdown Artifacts, and enforces a **Human-in-the-Loop (HITL)** confirmation gate with an immutable audit log before any action executes.

---

## Architecture

```text
User Request
 └── opscopilot_agent (LlmAgent · gemini-2.5-flash)
       ├── query_knowledge_base(query, limit=5)               [Parameterized SQLite KB]
       ├── draft_action_artifact(title, body, kind)           [Markdown Artifact + pending DB row]
       ├── execute_approved_action(action_id, approved, note) [HITL Gate + Idempotency + Audit Log]
       └── [Optional] McpToolset (via OPSCOPILOT_MCP_COMMAND)
```

---

## Prerequisites

- **Python:** 3.11+ (tested on Python 3.14)
- **API Key:** A Google AI Studio `GEMINI_API_KEY`

---

## Quick Start

```bash
# 1. Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install package and dev dependencies
pip install -e ".[dev]"

# 3. Configure environment variables
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY

# 4. Run locally with ADK Web UI or CLI
adk web
# or
adk run opscopilot
```

### Example Workflow
1. `"What does our runbook say when API latency spikes?"` -> Calls `query_knowledge_base`.
2. `"Draft a ticket to investigate Postgres connection pool saturation."` -> Calls `draft_action_artifact` (`status='pending'`).
3. `"Yes, approve and execute action act-<id>."` -> Calls `execute_approved_action(..., approved=True)`.

---

## Project Structure

```text
opscopilot/
├── opscopilot/
│   ├── __init__.py            # Exports agent module for ADK discovery
│   ├── agent.py               # LlmAgent + optional stdio McpToolset builder
│   ├── db.py                  # WAL SQLite schema, seed runbooks & audit log
│   └── tools.py               # KB search, Artifact drafter, HITL gate
├── evals/
│   └── opscopilot.evalset.json # Starter adk eval golden dataset
├── tests/
│   └── test_opscopilot.py     # Unit tests (KB, SQLi safety, HITL & idempotency)
├── docs/
│   ├── architecture.md        # HITL gate, MCP, Artifacts & eval design
│   ├── context.md             # Runtime & local commands
│   └── progress.md            # Sprint checklist
├── .env.example
└── pyproject.toml
```

---

## Testing & Linting

```bash
.venv/bin/pytest -v
.venv/bin/ruff check .
```

---

## Safety & Guardrails

- **Human-in-the-Loop (HITL):** `execute_approved_action` blocks execution unless `approved=True` is explicitly passed, and enforces an idempotency guard against double-execution.
- **SQL Injection Safety:** All SQLite queries are strictly parameterized.
- **Secrets & Local Data:** Never commit `.env`, `*.db`, `*.sqlite3`, or `artifacts/`.

## Documentation

- [Architecture & HITL Design](docs/architecture.md)
- [Context & Local Run Guide](docs/context.md)
- [Sprint Progress & Checklist](docs/progress.md)
