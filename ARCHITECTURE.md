# GripC0re — System Architecture

> **Version:** `0.5.0`
> **Stack:** FastAPI · SQLModel / SQLAlchemy · SQLite · Zero-Build Native ES Modules · `grip_graphics` v1.0

---

## 1. Architectural Principles

- **Modular monolith, zero premature microservices.** Single FastAPI process with domain-split routers (`routers/`) backed by a local SQLite database (`database.db`).
- **Zero-build native ES modules.** No webpack/vite/npm bundler — browser loads clean native modules under `static/js/`.
- **Strict visual specification layer.** `grip_graphics` v1.0 validates JSON specs (`extra="forbid"`) and deterministically renders theme-aware, XML-escaped SVGs.
- **Data integrity & security.** Epistemic status, source verification status, RBAC permissions, immutable XP/GP ledgers, and Fernet-encrypted BYOK credentials are strictly server-enforced.
- **Non-destructive evolution.** Existing `database.db` tables (28 total) and live ledger rows are preserved.

---

## 2. Repository Structure

```text
GripC0re/
├── main.py                     # FastAPI app bootstrap, lifespan migrations/seeding, security headers
├── config.py                   # Environment-driven configuration (APP_VERSION = "0.5.0", word limits, rewards)
├── security.py                 # bcrypt (cost 12), Fernet BYOK crypto, RBAC matrix, rate limiter
├── database.py                 # Engine creation, SQLite pragmas (FKs), additive migrations
├── models.py                   # 28 SQLModel tables & strict Enums
├── schemas.py                  # Request/response validation schemas
├── routes.py                   # Thin compatibility re-export of routers.api_router
├── routers/                    # Domain-split FastAPI APIRouters
│   ├── __init__.py             # Combines all routers into api_router
│   ├── common.py               # Shared helpers, slugifiers, rate limit, DTO mappers
│   ├── auth.py                 # /api/health, /api/meta, /api/auth/*, hardened /api/users*
│   ├── profiles.py             # /api/profiles/me, /api/profiles/{username}
│   ├── dossiers.py             # /api/problems*, visuals, refs, signals, connections, spark, trays
│   ├── graphics.py             # /api/graphics/templates, /api/graphics/preview
│   ├── investigations.py       # /api/investigations*, peer review
│   ├── challenges.py           # /api/rewards/*, /api/quests*, /api/leaderboard
│   ├── byok.py                 # /api/byok/*
│   └── admin.py                # /api/reports, /api/admin/*
├── grip_graphics/              # Standalone deterministic SVG graphics engine (v1.0)
│   ├── schema.py               # Strict Pydantic v2 schema (7 visual types)
│   ├── renderer.py             # Deterministic theme-aware SVG renderer + LRU cache
│   └── templates.py            # 6 structured visual templates
├── services/
│   ├── auth_service.py         # Sessions, email verify/reset tokens, RBAC dependencies, audit log
│   ├── rewards_service.py      # Immutable XP/GP ledgers, levels, achievements, atomic redemptions
│   └── byok_service.py         # Gemini/OpenAI/Anthropic/OpenRouter REST adapters + usage telemetry
├── templates/
│   └── index.html              # 3-tab shell (Explore · Workbench · Challenges), ?v=0.5.0
├── static/
│   ├── style.css               # Deduplicated Light Paper / Dark Obsidian design system
│   ├── motion.css              # Central --motion-* and --gfx-* tokens + studio builder styles
│   ├── icons.js                # Unified Lucide-compatible icon registry
│   └── js/                     # Zero-build native ES modules
│       ├── main.js             # Bootstrap & directional hash router + legacy redirects
│       ├── api.js              # Fetch wrapper with cookie creds & structured errors
│       ├── state.js            # App state, RBAC helper, theme & motion toggles
│       ├── utils.js            # esc(), safeUrl(), formatters, debounce, SVG download
│       ├── motion.js           # Nav slider, route sweep, scroll reveal, burst particles
│       ├── components/ui.js    # Avatar menu, modal, toast, figure viewer, auth prompts
│       └── views/              # explore, spark, dossier_detail, workbench, graphics_studio,
│                               # challenges, profile, settings, admin, auth
└── tests/
    ├── test_api.py             # 6 end-to-end API & security suites (incl. v0.5.0 parity)
    └── test_graphics.py        # 3 grip_graphics determinism/validation/XSS suites
```

---

## 3. Domain Model & Database Schema

```mermaid
erDiagram
    ENGINEERING_PROBLEM ||--o{ PROBLEM_APPROACH : has
    ENGINEERING_PROBLEM ||--o{ RESEARCH_REFERENCE : cites
    ENGINEERING_PROBLEM ||--o{ EXPERIMENT_PATH : suggests
    ENGINEERING_PROBLEM ||--o{ FEED_ITEM : surfaces
    ENGINEERING_PROBLEM ||--o{ PROBLEM_CONNECTION : source_of
    ENGINEERING_PROBLEM ||--o{ PROBLEM_CONNECTION : target_of
    USER ||--o{ TRAY : owns
    TRAY ||--o{ TRAY_ITEM : contains
    ENGINEERING_PROBLEM ||--o{ TRAY_ITEM : saved_in

    ENGINEERING_PROBLEM {
        int id PK
        string slug UK
        string title
        string domain
        json subdomains
        string statement
        string background
        string why_it_matters
        json known_limitations
        json open_questions
        string epistemic_status
        string scope_level
        string status
        bool is_featured
        datetime created_at
        datetime updated_at
    }

    PROBLEM_APPROACH {
        int id PK
        int problem_id FK
        string name
        string summary
        string maturity
        json strengths
        json limitations
        string source_url
    }

    RESEARCH_REFERENCE {
        int id PK
        int problem_id FK
        string title
        string source_type
        string authors_or_org
        int year
        string identifier
        string url
        string verification_status
        string epistemic_status
        string note
    }

    EXPERIMENT_PATH {
        int id PK
        int problem_id FK
        string title
        string objective
        string effort_estimate
        json hardware_requirements
        json software_requirements
        string methodology
        string success_metric
        string risk_or_failure_mode
    }

    FEED_ITEM {
        int id PK
        int problem_id FK
        string title
        string card_type
        string domain
        string source_url
        string content_snippet
        json highlight_terms
        string epistemic_status
        string effort_tag
        datetime created_at
    }

    PROBLEM_CONNECTION {
        int id PK
        int source_problem_id FK
        int target_problem_id FK
        string relationship_type
        string rationale
        string shared_concept
    }

    USER {
        int id PK
        string username UK
        string email UK
        string hashed_password
        string API_key
        string API_provider
    }

    TRAY {
        int id PK
        string name
        string description
        int user_id FK
        datetime created_at
    }

    TRAY_ITEM {
        int id PK
        int tray_id FK
        int problem_id FK
        string note
        datetime added_at
    }
```

### Epistemic & Verification Enums

**`EpistemicStatus`** (applied to problems, references, and signals):
- `verified` — Confirmed against primary documentation, source code, or reproducible specification.
- `research_finding` — Reported result from a peer-reviewed paper, preprint, or published technical study.
- `interpretation` — Engineering synthesis connecting multiple verified facts.
- `hypothesis` — Testable proposition requiring empirical verification.
- `unverified` — Promising signal or note pending source confirmation.

**`VerificationStatus`** (applied to `ResearchReference`):
- `verified_primary` — URL, title, author/org, and identifier directly verified.
- `verified_secondary` — Referenced from a credible secondary technical source.
- `needs_review` — User-submitted source awaiting independent verification.

**`CardType`** (existing GripC0re signal taxonomy):
- `friction` (coral) — Observed engineering pain point or limitation.
- `bridge` (teal) — Repo, library, or toolchain connecting layers/disciplines.
- `deep_dive` (amber) — Primary paper, spec, or technical deep-dive worth reading in full.
- `opportunity` (purple) — Scoped gap with a concrete investigation pathway.

---

## 4. API Contracts

All JSON responses follow explicit Pydantic/SQLModel read schemas. No route ever returns `hashed_password` or raw `API_key`.

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Health check with table counts and API version |
| `GET` | `/api/meta` | Returns enum vocabularies, domains, counts, and semantic color legend |
| `GET` | `/api/problems` | List/filter problems (`domain`, `epistemic_status`, `scope_level`, `q`, `card_type`) |
| `POST` | `/api/problems` | Create a new Engineering Problem Atlas entry |
| `GET` | `/api/problems/{slug}` | Full structured dossier (approaches, references, experiments, signals, connections) |
| `POST` | `/api/problems/{slug}/references` | Attach a new traceable reference (defaults to `needs_review`) |
| `POST` | `/api/problems/{slug}/experiments` | Attach a new experimentation pathway |
| `GET` | `/api/signals` | List/filter signal cards (`card_type`, `domain`, `epistemic_status`, `q`) |
| `POST` | `/api/signals` | Create a new signal card (`friction`/`bridge`/`deep_dive`/`opportunity`) |
| `GET` | `/api/connections` | Graph payload (`nodes` + `edges`) for cross-domain technical connections |
| `GET` | `/api/spark` | Focused single-problem discovery endpoint (`exclude` supported) |
| `GET` | `/api/trays` | List all local workspace trays (scoped by optional `user_id`) |
| `POST` | `/api/trays` | Create a new tray |
| `PATCH` | `/api/trays/{tray_id}` | Rename or update description |
| `DELETE` | `/api/trays/{tray_id}` | Delete a tray and its saved items |
| `POST` | `/api/trays/{tray_id}/items` | Save a problem into a tray (with optional note) |
| `PATCH` | `/api/trays/{tray_id}/items/{item_id}` | Update investigation note on a saved problem |
| `DELETE` | `/api/trays/{tray_id}/items/{item_id}` | Remove a problem from a tray |
| `GET` | `/api/users` | *(Hardened)* Returns safe `UserRead` only (never `hashed_password`/`API_key`) |
| `POST` | `/api/users` | *(Hardened)* Registers user, returns `UserRead`, handles duplicate email/username (`409`) |
| `GET` | `/api/users/{user_id}` | *(Hardened)* Returns safe `UserRead` |
| `GET` | `/api/users/{user_id}/trays` | Backward-compatible tray listing scoped to a user |
| `POST` | `/api/users/{user_id}/trays` | Backward-compatible tray creation scoped to a user |

---

## 5. Content & Research Source Strategy

1. **Seed dataset (`seed.py`)** is idempotent (keyed by unique `slug` / `title`) and contains only real, verified engineering problems, papers (arXiv IDs, titles, authors verified), official documentation, and real GitHub repositories.
2. **No silent fabrication.** When a user creates an entry via the UI/API, references default to `needs_review` and claims default to explicit user-selected epistemic tags.
3. **Future AI pipeline rule (Phase 6).** When `gemini_service.py` is implemented, all generated drafts must enter a `unverified` / `needs_review` state and cite retrieved URLs verbatim — never auto-promoted to `verified`.

---

## 6. Security & Data Hygiene Considerations

Issues found in `v0.1.0` and fixed in `v0.2.0`:
- **Fixed credential leak:** `GET /api/users`, `GET /api/users/{id}`, and `POST /api/users` previously returned the raw SQLModel `User` object, leaking `hashed_password` and `API_key`. Fixed via strict `response_model=UserRead` (and `has_api_key: bool` instead of raw key).
- **Fixed request-model mass assignment:** `POST /api/users/{user_id}/trays` previously accepted the raw `Tray` table model. Replaced with `TrayCreate`.
- **Safe URL handling:** All user-supplied URLs rendered as links validate scheme (`http://` or `https://` only) to block `javascript:` XSS.
- **XSS-safe frontend rendering:** All dynamic text interpolated into DOM uses escaping or `textContent`.
- **UTF-8 safe file reads:** `main.py` explicitly opens `templates/index.html` with `encoding="utf-8"` (fixes Windows `cp1252` crash on Unicode characters).
- **SQLite foreign key enforcement:** Enabled via `PRAGMA foreign_keys=ON` on SQLite connection hook.
- **Non-destructive additive migration:** Existing `database.db` tables (`user`, `feeditem`, `tray`) are migrated additively (`ALTER TABLE ... ADD COLUMN` only when columns are missing) without dropping data.
- **Deferred (documented):** Full JWT login/session enforcement for multi-user remote deployment should be activated before exposing GripC0re beyond localhost.

---

## 7. Design System Overview

GripC0re uses a **Lab Instrument** visual language designed to feel like an experimental engineering workbench rather than a SaaS dashboard:
- **Typography:** `IBM Plex Mono` / `JetBrains Mono` / system monospace for identifiers, telemetry, badges, epistemic tags, and slashed zeroes (`font-variant-numeric: slashed-zero`); `Inter` / clean system sans for long-form technical reading.
- **Color Palette (Default: Dark Lab; Toggle: Archival Paper):**
  - Canvas `#0B0D10`, Surface `#111419`, Elevated `#161A22`, Hairline Border `#242934`
  - Text Primary `#ECEEF2`, Secondary `#9AA3B2`, Muted `#636C7C`
  - **Signature Semantic Colors (preserved from existing repo assets):**
    - `Fricti0n` / Problem: `#E05A47` (Coral)
    - `Bridge` / Enabler: `#14B8A6` (Teal)
    - `Deep Dive` / Research: `#D97706` (Amber)
    - `0pportunity` / Experiment: `#A855F7` (Purple)
- **Surfaces:** Flat hairline borders, minimal radius (`4px–6px`), tight intentional density, zero glassmorphism, zero decorative gradients, functional hover/selection transitions only.
- **Responsive:** Fluid desktop workspace with sticky rail navigation, clean tablet collapse, and usable single-column mobile layout.
