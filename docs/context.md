# OpsCopilot — Context & Resume Guide

> **Last Updated:** 2026-12-11
> **Current Phase:** Implemented & Unit-Tested — Ready for `.env` + `adk web` / `adk eval`

---

## 1. Environment & Stack

- **Language / Runtime:** Python 3.14 (`/opt/homebrew/bin/python3`)
- **Framework:** `google-adk`
- **Dependencies (installed):** `google-adk` (`2.16.1`), `mcp` (`2.3.0`), `aiosqlite` (`0.22.1`), `pydantic`, `python-dotenv`, `pytest`, `ruff`
- **Virtual Env:** `.venv/` inside `opscopilot/` (active)

## 2. Environment Variables

See `.env.example`:
- `GEMINI_API_KEY` *(required for live `adk run` / `adk web`)*
- `OPSCOPILOT_MODEL` *(optional — defaults to `gemini-2.5-flash`)*
- `OPSCOPILOT_DB_PATH` *(optional — defaults to `./data/opscopilot.db`)*

## 3. Entrypoints & Commands

Run from `opscopilot/`:
- `.venv/bin/pytest -v` — Unit tests for KB, drafts, and HITL gate (6/6 passing)
- `.venv/bin/ruff check .` — Linting (passing)
- `.venv/bin/adk web` — Visual trace & HITL testing (requires `GEMINI_API_KEY` in `.env`)
