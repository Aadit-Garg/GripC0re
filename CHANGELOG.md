# Changelog

## [0.5.0] — 2026-12-30
### Added
- **Hero vs. Professional 3-Tab Navigation (`templates/index.html`, `static/js/main.js`):** Consolidated primary nav to **`Explore · Workbench · Challenges`**, removing `Map` from primary discovery while preserving **Connected problems** inside every dossier. Added top-right XP Level + GP pill and Avatar dropdown (`Profile`, `Settings & BYOK`, `Theme`, `Motion`, role-gated `Moderation / Admin`, `Sign out`), plus legacy hash route redirects.
- **GripGraphics Studio Visual Form Builder (`static/js/views/graphics_studio.js`):** Template-driven form editors (add, edit, reorder, remove rows) for **all 6 `grip_graphics` templates** (`engineering_process`, `system_architecture`, `technical_comparison`, `research_timeline`, `investigation_flow`, `bar_chart`) + `block_diagram` direction toggle, bidirectional collapsible **`Advanced: Edit Raw JSON`** panel, **Light Paper / Dark Obsidian** preview canvas toggle, standalone one-click **`.svg` export**, and integrated **Dossier Publisher** enforcing the `800`-word hard cap.
- **Workbench Workspace (`static/js/views/workbench.js`):** Unified professional workspace with four sub-tabs (`Trays`, `Investigations`, `Graphics Studio`, `AI Research`) and direct `Start Investigation` pre-linking from Dossier Next Step bars.
- **Hero/Pro Next Step Bar (`static/js/views/dossier_detail.js`):** Clear bottom action bar on every dossier (`Take Related Quest` primary hero action + `Start Investigation` secondary pro action).
- **Backend Router Modularisation (`routers/`):** Split monolithic `routes.py` (75 KB) into 8 focused domain routers (`auth`, `profiles`, `dossiers`, `graphics`, `investigations`, `challenges`, `byok`, `admin`) + `common.py`; kept `routes.py` as a thin compatibility re-export.
- **Zero-Build Frontend Modularisation (`static/js/`):** Split monolithic `static/app.js` (126 KB) into 16 clean native ES modules (`main.js`, `api.js`, `state.js`, `utils.js`, `motion.js`, `components/ui.js`, and `views/*`). Deduplicated `static/style.css` and `static/motion.css`, and bumped cache-busting query strings to `?v=0.5.0`.
- **v0.5.0 Verification Suite (`tests/test_api.py`):** Added `test_v050_router_parity_and_all_templates_preview` checking `0.5.0` health version, all 6 templates round-tripping through `/api/graphics/preview`, 3-tab shell markup, and `401` RBAC boundaries.

### Removed
- Deleted unused 0-byte legacy stubs (`services/gemini_service.py`, `services/scraper_service.py`, `templates/index.py`) and obsolete monolithic `static/app.js`.

## [0.4.0] — 2026-12-30
### Added
- **Internal Graphics Engine (`grip_graphics/`):** Standalone, zero-dependency, deterministic Python package validating strict JSON visual specifications (`SCHEMA_VERSION = "1.0"`) and rendering theme-aware, accessible, XML-escaped SVGs across **7 visual types**: `flowchart`, `block_diagram`, `architecture`, `sequence`, `timeline`, `comparison`, and `bar_chart`. Includes 6 authoring templates, LRU caching, and `grip_graphics/GRAPHICS_SCHEMA.md`.
- **Dossier Visuals & Authoring Studio (`#/dossiers/new`):** Embedded `grip_graphics` SVG diagrams on all 6 core dossiers (`dossier_visuals_seed.py`), one-click SVG export, configurable **400–700 word target / 800-word hard max** enforced both server-side and via live word meter, and live production SVG preview via `/api/graphics/preview`.
- **Unified Icon System (`static/icons.js`):** Single Lucide-compatible `24×24` stroke-only icon library (`stroke-width: 1.75`).
- **Central Motion Token System (`static/motion.css`):** Shared duration/easing/stagger tokens and theme-aware SVG CSS custom properties (`--gfx-*`).
- **UX Audit & Simplified Navigation (`UX_AND_IA.md`):** Consolidated 12+ competing destinations into **5 primary links** (`Discover`, `Dossiers`, `Investigations`, `Challenges`, `Profile`), with `Overview · Signals · Map · Spark` as contextual discovery lenses.

## [0.3.0] — 2026-12-30
### Added
- **Full Auth, Sessions & RBAC (`security.py`, `services/auth_service.py`):** bcrypt (cost 12) password hashing, SHA-256-hashed HTTP-only cookie sessions, session listing & revocation, email verification + password reset one-time hashed tokens (with local dev outbox), rate limiting, centralized 5-role permission matrix (`guest`, `member`, `contributor`, `moderator`, `admin`), account deletion, and public/editable user profiles.
- **Investigations & Peer Review:** Structured technical investigation logs (`objective`, `hypothesis`, `methodology`, `tools_components`, `results`, `failures`, `conclusions`), draft/submit workflow, peer review ratings, self-review prevention, and moderator approval pipeline.
- **Server-Authoritative Gamification (`services/rewards_service.py`):** Immutable `XPTransaction` & `GPTransaction` ledgers with unique `idempotency_key` deduplication, 8-level progression curve, achievements auto-unlock, active & seasonal quests, reward marketplace with atomic GP redemption, contribution streaks, and global/domain leaderboards.
- **BYOK AI Integration (`services/byok_service.py`):** Provider-independent adapter architecture supporting verified official REST APIs for Google Gemini, OpenAI, Anthropic, and OpenRouter. Fernet encryption at rest with key outside DB, masked key identifiers, validation endpoint, zero silent fallback, log/error redaction, and `AIUsageRecord` tracking.
- **Moderation & Admin Panel:** Review queue (investigations, references, quest submissions, reports), role management, quest/reward creation, and append-only `AuditLog`.
- **Editorial Motion Design System (`templates/index.html`, `static/style.css`, `static/app.js`):** Stripe Press / Distill.pub / Linear / Are.na inspired UI (`Newsreader` + `Inter` + `JetBrains Mono`), light warm paper default + obsidian dark toggle, `prefers-reduced-motion`-compliant transitions, animated XP bar, and GP celebration toasts.
- **Documentation Suite:** Added `DATABASE_SCHEMA.md`, `SECURITY.md`, `REWARDS_ECONOMY.md`, `BYOK_INTEGRATION.md`, `DESIGN_SYSTEM.md`, and `.env.example`.

## [0.2.0] — 2026-12-29
- Engineering Problem Atlas vertical slice, 6 verified Electronics + CS problems, 19 verified primary sources, signals, connections map, trays, hardened `UserRead` API, and initial doc suite.

## [0.1.0] — Prior Baseline
- Initial FastAPI + SQLModel + SQLite skeleton and concept brand SVGs.
