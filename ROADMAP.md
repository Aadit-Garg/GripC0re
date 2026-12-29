# GripC0re — Development Roadmap

## Phase 0 — Reconnaissance *(Completed)*
- [x] Inspect existing FastAPI/SQLModel repository, dependencies, SQLite DB, and brand assets
- [x] Audit existing security, schema, and runtime defects (raw `User` exposure, unvalidated `Annotated` types, UTF-8 read bug)
- [x] Verify real engineering references (papers, arXiv IDs, official repos, docs)

## Phase 1 — Product Definition *(Completed)*
- [x] `PRD.md` with interpretation, users, 3 product directions, recommended direction, MVP scope, IA, journeys
- [x] Separate confirmed requirements, proposed features, and unresolved product decisions

## Phase 2 — Architecture *(Completed)*
- [x] `ARCHITECTURE.md` with domain model ERD, API contracts, security hardening, and content integrity strategy
- [x] `ARCHITECTURE_DECISIONS.md` (ADR-001 through ADR-006)
- [x] Non-destructive migration strategy for existing SQLite database

## Phase 3 — Design System *(In Progress)*
- [x] Lab Instrument color tokens + signature coral/teal/amber/purple signal semantics
- [x] Dark Lab default + Archival Paper toggle (honoring existing SVG palette)
- [x] Monospace telemetry & slashed zero (`0`) typography, responsive rail layout

## Phase 4 — Core MVP Implementation *(In Progress)*
- [ ] Hardened `models.py`, `schemas.py`, `config.py`, `database.py` with additive migration
- [ ] Complete REST API for Problems, References, Experiments, Signals, Connections, Spark, and Trays
- [ ] Verified seed dataset (`seed.py`) covering 6 niche Electronics + CS engineering problems
- [ ] Full working SPA (`Discover`, `Problem Detail`, `Signals`, `Connections`, `Spark`, `Trays`, `Submit`)

## Phase 5 — Validation *(Pending)*
- [ ] Automated API test suite (`pytest` / `TestClient`) on isolated temp database
- [ ] End-to-end live browser verification (navigation, filters, detail view, connections map, trays persistence, submit flow, responsive mobile layout)
- [ ] Error states, empty states, XSS/URL safety, accessibility & keyboard checks

## Phase 6 — Expansion *(Future — post-MVP validation)*
- [ ] First-class **Experimental Projects** lab logs (hardware BOM, measurements, plots, failure logs)
- [ ] Human-in-the-loop source verification workflow & citation health checker (dead link / DOI checks)
- [ ] Optional BYOK extraction assistant (`services/gemini_service.py`) strictly outputting `needs_review` drafts
- [ ] Controlled source ingestion (`services/scraper_service.py`) with deduplication & domain filters
- [ ] Full JWT login/registration UI & per-user workspace isolation for hosted deployment
- [ ] Alembic database migrations & PostgreSQL support
- [ ] Full-text search (`FTS5` in SQLite) and citation export (BibTeX / Markdown)
