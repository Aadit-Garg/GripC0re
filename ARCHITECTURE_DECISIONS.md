# Architecture Decision Records (ADRs)

## ADR-001 — Keep FastAPI + SQLModel + SQLite Monolith
- **Date:** 2026-12-29
- **Status:** Accepted
- **Context:** The existing repository uses FastAPI, SQLModel, SQLAlchemy, and SQLite with a working Python 3.14 virtualenv.
- **Decision:** Keep the modular monolith architecture and single SQLite database (`database.db`) with `PRAGMA foreign_keys=ON`.
- **Consequences:** Zero extra infrastructure, instant local startup, simple backup, straightforward future switch to PostgreSQL via `DATABASE_URL` env var.

## ADR-002 — Synthesize Signal Feed with Engineering Problem Atlas
- **Date:** 2026-12-29
- **Status:** Accepted
- **Context:** The earlier `README.md` envisioned an AI-curated bento digest ("sleek brainrot"), while the Master Directive mandates a deep, traceable engineering discovery platform that avoids shallow aggregation and AI slop.
- **Decision:** Make the **Engineering Problem Atlas** the primary data model and keep the existing four signal types (`friction`, `bridge`, `deep_dive`, `opportunity`) as first-class views and linked components of each problem.
- **Consequences:** Users still get the dense, scannable, color-coded discovery experience, while every signal leads directly to structured context, limitations, open questions, and verifiable sources.

## ADR-003 — First-Class Epistemic Status & Source Verification
- **Date:** 2026-12-29
- **Status:** Accepted
- **Context:** Technical discovery fails when verified facts, research findings, interpretations, and hypotheses are blurred together.
- **Decision:** Enforce explicit `EpistemicStatus` (`verified`, `research_finding`, `interpretation`, `hypothesis`, `unverified`) and `VerificationStatus` (`verified_primary`, `verified_secondary`, `needs_review`) enums on problems, references, and signals.
- **Consequences:** Slight extra metadata per entry, massively higher intellectual trust and clean governance for future user/AI contributions.

## ADR-004 — Non-Destructive Additive Migration for Existing SQLite DB
- **Date:** 2026-12-29
- **Status:** Accepted
- **Context:** `database.db` already contains a real `user` row alongside empty `feeditem` and `tray` tables.
- **Decision:** Run idempotent additive `ALTER TABLE` checks on startup to add new columns to existing tables (`feeditem`, `tray`) while preserving every existing row. Never drop tables on boot.
- **Consequences:** Existing data stays intact; future production scaling should move to Alembic once schemas stabilize.

## ADR-005 — Zero-Build Vanilla JS SPA with Dual Lab/Paper Theme
- **Date:** 2026-12-29
- **Status:** Accepted
- **Context:** The existing repo has zero Node/npm toolchain and serves static files directly from FastAPI. Also, `README.md` calls for dark monospace while SVG brand assets use warm parchment paper (`#FEF9F0`).
- **Decision:** Build the MVP UI in clean, modular vanilla HTML/CSS/JS with zero build step. Default to the **Dark Lab Instrument** theme and include a lightweight **Archival Paper** toggle preserving the `#FEF9F0` parchment identity.
- **Consequences:** Zero frontend build overhead, fast iteration, instant local startup, and honors both existing brand expressions.

## ADR-006 — Harden User Routes & Defer Full Auth / BYOK / Scraping
- **Date:** 2026-12-29
- **Status:** Accepted
- **Context:** Existing `routes.py` exposed raw `hashed_password` and `API_key`, and `services/gemini_service.py` & `services/scraper_service.py` were empty 0-byte stubs.
- **Decision:** Immediately fix credential leaks via `UserRead` schemas and input validation. Keep local-first Atlas/Tray usage frictionless without forcing login on localhost. Defer JWT auth enforcement, live scraping, and BYOK extraction to Phase 6 — and never add fake stubs pretending to call an LLM or scraper.
- **Consequences:** Safe API surface immediately, honest MVP scope, clear extension seam for Phase 6.
