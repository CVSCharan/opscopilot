# OpsCopilot — Progress Tracker

> **Last Updated:** 2026-12-11
> **Current Milestone:** Implemented & Unit-Tested — Ready for live `adk web` / `adk eval`

---

## Sprint Checklist

- [x] Create `opscopilot/` project folder with `README.md`, `.gitignore`, `.env.example`, and `docs/`
- [x] Draft Plan-First `docs/architecture.md`, `docs/context.md`, and `docs/progress.md`
- [x] Initialize standalone `.git` repository inside `opscopilot/`
- [x] Get user sign-off on `docs/architecture.md`
- [x] Set up `.venv` and install `google-adk`, `mcp`, `aiosqlite`, `pytest`, and `ruff`
- [x] Implement SQLite KB, draft artifacts, HITL gate, `opscopilot/agent.py`, and `pytest` tests (6/6 passing, `ruff` clean)
- [x] Add starter `adk eval` dataset (`evals/opscopilot.evalset.json`)
- [ ] Configure `.env` with `GEMINI_API_KEY` and run live `adk web` / `adk eval` verification

---

## Blockers / Open Questions

- Add `GEMINI_API_KEY` to `opscopilot/.env` (copy from `.env.example`) for live `adk web` / `adk eval` runs.
