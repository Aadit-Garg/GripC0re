<p align="center">
  <img src="Promotional_assets/Logo.png" alt="GripC0re" width="420">
</p>

<p align="center">
  <em>Where strange engineering rabbit holes actually start — concise visual briefings, messy bench notes, and deterministic engineering diagrams.</em>
</p>

---

## What is GripC0re?

GripC0re is a local-first **engineering discovery and experimentation platform** built for curious builders exploring overlooked problems across **electronics, embedded systems, robotics, and computer science**.

Instead of a noisy social feed or a dry academic directory, GripC0re splits cleanly into **Hero** and **Professional** experiences:

### Hero Experience (Zero login walls)
- **Visual Briefings (Dossiers):** Concise 3-minute engineering briefings (`400–700` word target, `800`-word hard cap) paired with deterministic, theme-aware **`grip_graphics` SVG diagrams** and verified primary references.
- **Spark Deck:** Tactile 3D index-card stack (`←` Pass, `Space` Open briefing, `→` Save to bench).
- **Weekend Challenges:** Bite-sized tasks tied to real problems that earn XP for lasting reputation and redeemable Grip Points (GP).

### Professional Workbench
- **Bench Trays:** Organize saved rabbit holes, diagrams, and quick notes.
- **Bench Notes (Investigations):** Structured lab logs that explicitly welcome dead ends, simulations, and partial experiments—with peer review and self-review protection.
- **GripGraphics Studio:** Form-driven visual builder for all **6 `grip_graphics` v1.0 templates** (plus a synced collapsible raw JSON drawer), Paper/Dark preview toggle, `Fit / 100%` zoom, standalone **`.svg` export**, and integrated briefing publisher.
- **BYOK AI Partner:** Optional **Bring-Your-Own-Key** research assistant supporting **Google Gemini, OpenAI, Anthropic, and OpenRouter**—Fernet-encrypted at rest outside the DB, masked identifiers, zero silent fallback.

---

## Architecture

- **Backend:** FastAPI + SQLModel + SQLite (`28` tables, non-destructive additive migrations), split into domain routers under `routers/` (`auth`, `profiles`, `dossiers`, `graphics`, `investigations`, `challenges`, `byok`, `admin`).
- **Internal Graphics Engine (`grip_graphics/`):** Zero-dependency Python package validating strict Pydantic v2 JSON specs (`SCHEMA_VERSION = "1.0"`) and rendering deterministic, XML-escaped, theme-aware SVGs across 7 visual types (`flowchart`, `block_diagram`, `architecture`, `sequence`, `timeline`, `comparison`, `bar_chart`).
- **Frontend:** Zero-build native ES modules under `static/js/`, unified stroke iconography (`static/icons.js`), native CSS `@layer` design system (`static/style.css` — Light Paper `#F8F8F6` & matte Dark Obsidian `#111214`), and mechanical micro-interactions (`static/motion.css`, `static/js/motion.js` — hover-hold the **GRIPC0RE** rotor or type `rev`).
- **Security:** `bcrypt` password hashing (cost 12), SHA-256-hashed HTTP-only cookie sessions, 5-role RBAC matrix, rate limiting, strict `esc()` XSS escaping, Fernet-encrypted BYOK credentials, and append-only audit logs.

---

## Quick Start

### Windows (PowerShell)

```powershell
git clone https://github.com/Aadit-Garg/GripC0re.git
cd GripC0re
python -m venv venv
.\venv\Scripts\pip install -r requirements.txt
.\venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### Linux / macOS

```bash
git clone https://github.com/Aadit-Garg/GripC0re.git
cd GripC0re
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000
```

Open:
- App: `http://127.0.0.1:8000`
- Interactive OpenAPI Docs: `http://127.0.0.1:8000/docs`

Copy `.env.example` to `.env` if you want custom secrets or BYOK encryption keys.

### Run Tests

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

---

## Documentation

- [`STATUS.md`](STATUS.md) — Current verified state & database snapshot
- [`UX_AND_IA.md`](UX_AND_IA.md) — Hero vs. Pro navigation & information architecture
- [`ARCHITECTURE.md`](ARCHITECTURE.md) — System design & directory layout
- [`DATABASE_SCHEMA.md`](DATABASE_SCHEMA.md) — 28-table relational model
- [`SECURITY.md`](SECURITY.md) — Auth, RBAC, and BYOK security guarantees
- [`REWARDS_ECONOMY.md`](REWARDS_ECONOMY.md) — Immutable XP/GP ledger & anti-abuse rules
- [`BYOK_INTEGRATION.md`](BYOK_INTEGRATION.md) — Provider adapter architecture
- [`grip_graphics/GRAPHICS_SCHEMA.md`](grip_graphics/GRAPHICS_SCHEMA.md) — Visual spec schema & versioning
- [`CHANGELOG.md`](CHANGELOG.md) — Release history

---

## License

See [`LICENSE`](LICENSE).
