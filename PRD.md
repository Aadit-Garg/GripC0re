# GripC0re — Product Requirements Document (PRD)

> **Status:** Active MVP Specification (`v0.2.0`)
> **Last Updated:** 2026-12-29

This document separates **Confirmed Requirements** (grounded in the existing repository and the Master Product & Engineering Directive), **Proposed Features** (recommendations made to realize the MVP), and **Unresolved Product Decisions** (open choices requiring future user alignment).

---

## 1. Interpretation of GripC0re

GripC0re is a **research and discovery instrument** for niche engineering problems at the intersection of **electronics, hardware, embedded systems, and computer science**.

It synthesizes two core truths already present in this project:
1. From the existing repository: *Developer feeds ignore hardware/ENC disciplines, and real project ideas hide in scattered friction points — missing drivers, protocol bottlenecks, silicon limits, and unmaintained tooling.* Its four signal primitives — **Fricti0n**, **Bridge**, **Deep Dive**, and **0pportunity** — form an unusually clear epistemic loop.
2. From the Master Directive: *GripC0re must not become a generic feed, blog, GitHub clone, or AI-slop aggregator.* It must reward depth, verifiable primary sources, and intellectual honesty so an engineer arrives with curiosity and leaves with a defensible direction to investigate.

**Core equation:**
`Friction (observed pain)` + `Deep Dive (verified theory/source)` + `Bridge (existing tool/enabler)` → `Problem Atlas Entry` → `0pportunity (scoped experiment)`

---

## 2. The Problem GripC0re Solves

Mainstream engineering discovery tools optimize for **recency, popularity, and software-only trends**:
- Popularity ranking actively buries niche, high-leverage hardware/systems problems.
- Tutorials teach *solved* paths; they rarely map *unsolved limitations*, failure modes, or measurement gaps.
- Summaries blur the line between verified benchmark results, author speculation, and unverified ideas.
- Engineers who bridge hardware and software (e.g., motor control, RF/LoRa, TinyML on MCUs, open-source FPGA/EDA, protocol decoding) have no structured workspace to move from *"wait, why does this fail?"* to *"here is a testable hypothesis and the primary literature."*

---

## 3. Intended Primary Users

| Persona | Profile | Primary Job-to-be-Done |
|---|---|---|
| **Cross-Disciplinary Builder (Primary)** | ENC/ECE/CS students, firmware & embedded engineers, independent hardware hackers | Discover underexplored problems spanning software and physical systems, verify existing approaches, and scope realistic bench experiments |
| **Independent Researcher (Primary)** | Systems researchers, open-source maintainers, lab engineers | Map known limitations and open questions across adjacent domains (e.g., DSP + ML, EDA + compilers) with traceable citations |
| **Technical Curator / Contributor (Secondary)** | Engineers documenting real frictions, failure logs, or obscure repos | Contribute structured problem notes and verified references without fighting blog formatting or social algorithms |

---

## 4. Three Possible Product Directions

### Direction A — Automated AI Feed Aggregator ("BYOK Daily Digest")
- **Concept:** Scrape Reddit/GitHub/HN continuously, run LLM summarization via user API keys, render a dense bento digest.
- **Strengths:** Matches the earliest `README.md` sketch; feels automated.
- **Risks:** Directly violates the product philosophy if unverified LLM output fills the app; scraping reliability and rate limits dominate engineering effort before product value is proven; risks becoming another shallow aggregator.

### Direction B — Community Discussion & Project Showcase Network
- **Concept:** Accounts, posting, comments, upvotes, project logs, and social discovery.
- **Strengths:** User-generated growth potential.
- **Risks:** Empty-room problem on day one; turns quickly into a GitHub/Hackaday clone; requires moderation, auth UX, and social mechanics before the core knowledge model is validated.

### Direction C — Structured Engineering Problem Atlas & Signal Discovery Engine *(Recommended)*
- **Concept:** A curated, citation-backed **Problem Atlas** paired with a **Signal Discovery** interface built around GripC0re's four primitives (**Fricti0n**, **Bridge**, **Deep Dive**, **0pportunity**), cross-domain **Technical Connections**, and lightweight **Trays** for turning curiosity into active investigations.
- **Strengths:**
  - Delivers immediate, unmistakable value on day one with zero API keys or fake scrapers required.
  - Naturally enforces data integrity: every claim carries an epistemic status (`verified`, `research_finding`, `interpretation`, `hypothesis`, `unverified`) and every reference tracks its verification state.
  - Uses the existing repo's visual vocabulary (4 card types, semantic colors, slashed `0`, Trays) while eliminating the "brainrot feed" risk.
  - Architecturally ready to layer in optional human-reviewed scraping or BYOK assisted extraction later (Phase 6) *without restructuring the schema*.

---

## 5. Recommended Direction & Justification

**Recommendation: Direction C — Structured Engineering Problem Atlas & Signal Discovery Engine.**

Why:
1. It honors both the repo's unique **Fricti0n / Bridge / Deep Dive / 0pportunity** framework and the Master Directive's mandate for **depth over volume**.
2. Every engineering artifact is traceable to a real primary source (arXiv paper, official docs, GitHub repository, specification).
3. It works completely offline/locally once seeded, with zero fabricated demo data and zero external API fragility.
4. It validates the hardest part of GripC0re first: *does the structured problem-to-experiment model make an engineer genuinely want to investigate?*

---

## 6. MVP Scope

### Confirmed Requirements (Existing Repo + Master Directive)
- FastAPI + SQLModel + SQLite foundation preserved and hardened.
- Preserve existing `user` table data in `database.db` (non-destructive schema evolution).
- Electronics + CS treated as a single unified engineering audience.
- Four signal types retained (`friction`, `bridge`, `deep_dive`, `opportunity`) with color-coded semantics.
- Named **Trays** for collecting ideas/problems into investigation sets.
- Traceable references with explicit epistemic distinction (no fabricated citations or fake functionality).
- High-density, restrained technical lab UI (no generic SaaS dashboard, no AI gradients, no glassmorphism).

### Proposed MVP Features (Built in `v0.2.0`)
1. **Discovery Engine (`/` / Atlas Overview):** Curated problem cards with domain filter, maturity/epistemic filter, signal-type filter, instant search, and intentional anti-infinite-scroll density.
2. **Engineering Problem Atlas Entry (Detail View):** Structured deep-dive page/drawer showing:
   - Problem statement, domain, sub-domains, difficulty/scope, status
   - Background & context, *why it matters*
   - Existing approaches (structured items with strengths & trade-offs)
   - Known limitations
   - Open questions
   - Experimentation pathways (concrete bench/software experiments with hardware/software requirements and measurable criteria)
   - Traceable **References** (type, author/org, year, URL, verification status, epistemic tag, exact note)
   - **Signals** (`friction`, `bridge`, `deep_dive`, `opportunity`) linked to the problem with color-coded highlight terms
   - **Technical Connections** (bidirectional links to related problems with explicit relationship rationale — e.g., *"shares constraint"*, *"enables"*, *"contrasts approach"*)
3. **Signal Stream View (`Signals`):** Cross-problem bento view of all Fricti0n, Bridge, Deep Dive, and 0pportunity cards with semantic highlight legend and quick jump to the parent problem.
4. **Connections Matrix / Map (`Connections`):** Interactive structured explorer showing how seemingly unrelated domains and problems connect via shared technical constraints (e.g., *TinyML memory limits ↔ Embedded Rust debuggability*, *Sensorless FOC ↔ RF/LoRa timing synchronization*).
5. **Trays (`Trays`):** Persistent, backend-backed named collections in SQLite. Add/remove problems from any view, create/rename/delete trays, add investigation notes per saved problem.
6. **Epistemic Focus Filter & Legend:** Filter references/claims by epistemic status (`verified`, `research_finding`, `interpretation`, `hypothesis`, `unverified`) so readers always know what is proven vs hypothesized.
7. **Contribution API + Minimal Add Form (`+ Submit`):** Real backend-validated form and REST endpoint to add new problems, signals, references, and experimental notes directly into SQLite (no mock submissions).
8. **Focused Spark Mode (`Spark`):** Intentional single-problem focus view (honoring the README's "niche scan" button concept) that surfaces one underexplored problem at a time with its core unresolved question and next experiment.

### Explicitly OUT of MVP (Deferred to Phase 6)
- Automated background web scraping of Reddit/HN/GitHub (prone to noise and anti-bot blocks; requires curation pipeline first).
- Mandatory user authentication / multi-tenant OAuth / public social profiles (backend security bugs fixed now; full auth UX deferred until multi-user hosting is chosen).
- Live LLM summarization / BYOK Gemini execution (no fake stubs; empty `services/` files remain documented extension points).
- Upvotes, comments, follower graphs, notifications.
- Graph database / vector embeddings / microservices.

---

## 7. Information Architecture

```text
GripC0re
├── Discover (Atlas)        — Default landing: curated problems, domain/signal filters, search
├── Problem Detail          — Full structured Atlas record: context, approaches, limits,
│   ├── Claims & Sources    — Epistemic status badges + traceable external URLs
│   ├── Experiment Paths    — Actionable bench/software investigation blueprints
│   └── Connected Problems  — Explicit cross-domain technical bridges
├── Signals                 — Bento view of Fricti0n / Bridge / Deep Dive / 0pportunity cards
├── Connections             — Cross-domain relationship explorer (SVG graph + structured table)
├── Spark                   — Single-item focused discovery mode ("look at one deeply")
├── Trays                   — Named SQLite-backed collections + personal investigation notes
└── Submit                  — Add a new problem or reference with epistemic metadata
```

---

## 8. Primary User Journeys

1. **Curiosity → Investigation (Core MVP Journey):**
   Engineer opens GripC0re → scans curated problems by domain (e.g., *Embedded ML*, *Power & Control*, *RF & Comms*, *EDA & Hardware*, *Open Silicon*, *Instrumentation*) → clicks a problem → reads *Why it matters*, *Existing approaches*, and *Known limitations* → verifies a linked primary paper/repo → sees a related *Bridge* signal and a cross-domain connection → saves the problem to a Tray (`"weekend bench"`) with a note on the experiment they want to run.
2. **Signal-First Discovery:**
   Engineer opens **Signals** → filters to `fricti0n` (coral) or `0pportunity` (purple) → spots a concrete gap with highlighted technical terms → opens the parent Problem Atlas entry for full context and citations.
3. **Cross-Domain Serendipity:**
   Engineer opens **Connections** → selects a node or domain bridge → discovers how a constraint in one field (e.g., deterministic timing or memory overhead) transfers to another.
4. **Research Logging:**
   Engineer opens **Submit** → records a new engineering problem or attaches a verified reference with explicit epistemic status → entry persists in SQLite and appears immediately in Discovery.

---

## 9. Unresolved Product Decisions

These decisions are intentionally left open for the project owner rather than assumed:

1. **Hosting & Multi-User Model:** Will GripC0re run primarily as a *local-first personal research workbench* or a *publicly hosted community platform*? (MVP runs cleanly local-first; multi-user auth/permissions are deferred.)
2. **Default Theme Polarity:** The existing `README.md` specifies a *dark monospace* surface, whereas the existing SVG diagrams use *warm parchment paper* (`#FEF9F0`). MVP adopts a **dark lab-instrument theme** by default (matching the README and `static/style.css`) with a light **Archival Paper** toggle so both brand expressions are preserved — owner to confirm canonical default.
3. **Human Curation vs AI-Assisted Extraction:** Once the core Atlas holds 20–50 verified problems, should BYOK Gemini (`services/gemini_service.py`) act strictly as a *drafting assistant requiring human verification*, or run automated cache-miss generation? (Current directive favors strict human verification.)
4. **Experiment Logs Schema Depth:** Should **Experimental Projects** become a first-class top-level entity with revision history and attached benchmark CSVs/plots in Phase 6?
5. **Licensing for Contributed Research Notes:** Code is MIT; content licensing (e.g., CC-BY-SA-4.0) for community-contributed problem dossiers is undecided.
