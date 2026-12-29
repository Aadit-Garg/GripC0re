# Contributing to GripC0re

Thank you for helping build a high-signal engineering research platform.

## Core Contribution Rule: Research Integrity

GripC0re's value depends entirely on trustworthy technical content. When submitting or editing problems, signals, or references:

1. **Never fabricate** papers, arXiv IDs, authors, benchmark numbers, quotes, or GitHub URLs.
2. **Always tag epistemic status accurately:**
   - `verified` — directly confirmed from primary docs, code, or specifications
   - `research_finding` — reported in a published paper, preprint, or empirical study
   - `interpretation` — synthesis across sources
   - `hypothesis` — testable idea awaiting experimental proof
   - `unverified` — promising lead pending source verification
3. **Prefer primary sources:** official documentation, specifications, source repositories, and peer-reviewed or arXiv papers over blog summaries.
4. **Document limitations and failures.** What breaks, what doesn't scale, and what remains unresolved matter more than hype.

## Local Development

```powershell
# Using the existing virtual environment
.\venv\Scripts\python.exe -m uvicorn main:app --reload
```

App runs at `http://127.0.0.1:8000` (API docs at `http://127.0.0.1:8000/docs`).

## Running Tests

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

*(Uses an isolated temporary SQLite DB — never mutates `database.db`.)*

## Architecture Guidelines

- Keep `routes.py` thin; validate inputs with SQLModel/Pydantic schemas in `schemas.py`.
- Never return raw `User` rows (always use `UserRead`).
- Never silently drop or rewrite existing database tables.
- Update `ARCHITECTURE.md`, `ARCHITECTURE_DECISIONS.md`, and `CHANGELOG.md` for structural changes.
- Keep UI restrained: no generic SaaS clutter, decorative gradients, or unescaped user HTML.
