<p align="center">
  <img src="Promotional_assets/Logo.png" alt="GripC0re" width="420">
</p>

<p align="center">
  <em>Where strange engineering rabbit holes actually start — concise visual briefings, messy bench notes, and deterministic engineering diagrams.</em>
</p>

---

## Inside GripC0re

### Explore — *The Open Late-Night Workshop*
Warm welcome strip, zero login walls to browse, instant random problem launcher, topic filters, and calm 4-element briefing cards.

<p align="center">
  <img src="docs/screenshots/explore.png" alt="GripC0re Explore landing page" width="100%">
</p>

### Visual Briefing (Dossier) & Embedded `grip_graphics` SVG Plates
Concise technical briefings paired with wide dot-grid blueprint figure plates, one-click Zoom and `.svg` export, slide-over BYOK AI partner, and plain-English *"How to read this"* captions.

<p align="center">
  <img src="docs/screenshots/dossier-detail.png" alt="GripC0re Visual Dossier with embedded grip_graphics block diagram" width="100%">
</p>

### Spark Deck & Weekend Challenges
<table>
  <tr>
    <td width="50%" valign="top">
      <p align="center"><strong>3D Spark Deck</strong><br><sub>Keyboard-driven discovery cards (<code>←</code> Pass · <code>Space</code> Open · <code>→</code> Save)</sub></p>
      <img src="docs/screenshots/spark-deck.png" alt="GripC0re 3D Spark Deck" width="100%">
    </td>
    <td width="50%" valign="top">
      <p align="center"><strong>Weekend Challenges</strong><br><sub>Verifiable engineering tasks earning XP &amp; redeemable GP</sub></p>
      <img src="docs/screenshots/challenges.png" alt="GripC0re Weekend Challenges" width="100%">
    </td>
  </tr>
</table>

---

## Deterministic Diagrams (`grip_graphics` v1.0)

GripC0re includes a zero-dependency Python engine (`grip_graphics/`) that turns strict JSON specifications (`SCHEMA_VERSION = "1.0"`) into deterministic, XML-escaped, theme-aware SVGs across **7 visual types** (`flowchart`, `block_diagram`, `architecture`, `sequence`, `timeline`, `comparison`, `bar_chart`).

<table>
  <tr>
    <td width="50%" valign="top">
      <p align="center"><strong>Engineering Process Flow</strong></p>
      <img src="docs/screenshots/grip-graphics-engineering_process.svg" alt="grip_graphics engineering process flow SVG" width="100%">
    </td>
    <td width="50%" valign="top">
      <p align="center"><strong>System Architecture Layers</strong></p>
      <img src="docs/screenshots/grip-graphics-system_architecture.svg" alt="grip_graphics layered architecture SVG" width="100%">
    </td>
  </tr>
</table>

---

## Architecture & Concept Diagrams

<p align="center">
  <img src="docs/assets/architecture-overview.svg" alt="GripC0re Architecture Overview" width="100%">
</p>

<table>
  <tr>
    <td width="50%" valign="top">
      <p align="center"><strong>BYOK AI Architecture</strong></p>
      <img src="docs/assets/byok-architecture.svg" alt="BYOK AI Provider Architecture" width="100%">
    </td>
    <td width="50%" valign="top">
      <p align="center"><strong>Global Signal Pool</strong></p>
      <img src="docs/assets/global-feed-pool.svg" alt="Global Signal Pool Concept" width="100%">
    </td>
  </tr>
</table>

<details>
<summary><strong>More visuals &amp; product concept art</strong></summary>
<br>
<p align="center">
  <img src="docs/assets/bento-grid-concept.svg" alt="Bento Grid Concept" width="100%">
</p>
<p align="center">
  <img src="docs/assets/roadmap.svg" alt="GripC0re Roadmap Diagram" width="100%">
</p>
<p align="center">
  <img src="Promotional_assets/Details.png" alt="GripC0re Details Overview" width="100%">
</p>
</details>

---

## What is GripC0re?

GripC0re is a local-first **engineering discovery and experimentation platform** built for curious builders exploring overlooked problems across **electronics, embedded systems, robotics, and computer science**.

### Hero Experience (Zero login walls)
- **Visual Briefings (Dossiers):** Concise 3-minute engineering briefings (`400–700` word target, `800`-word hard cap) paired with deterministic `grip_graphics` SVG diagrams and verified primary references.
- **Spark Deck:** Tactile 3D index-card stack (`←` Pass, `Space` Open briefing, `→` Save to bench).
- **Weekend Challenges:** Bite-sized tasks tied to real problems that earn XP for lasting reputation and redeemable Grip Points (GP).

### Professional Workbench
- **Bench Trays:** Organize saved rabbit holes, diagrams, and quick notes.
- **Bench Notes (Investigations):** Structured lab logs that explicitly welcome dead ends, simulations, and partial experiments—with peer review and self-review protection.
- **GripGraphics Studio:** Form-driven visual builder for all **6 `grip_graphics` v1.0 templates** (plus a synced collapsible raw JSON drawer), Paper/Dark preview toggle, `Fit / 100%` zoom, standalone **`.svg` export**, and integrated briefing publisher.
- **BYOK AI Partner:** Optional **Bring-Your-Own-Key** research assistant supporting **Google Gemini, OpenAI, Anthropic, and OpenRouter**—Fernet-encrypted at rest outside the DB, masked identifiers, zero silent fallback.

---

## Architecture Summary

- **Backend:** FastAPI + SQLModel + SQLite (`28` tables, non-destructive additive migrations), split into domain routers under `routers/` (`auth`, `profiles`, `dossiers`, `graphics`, `investigations`, `challenges`, `byok`, `admin`).
- **Graphics Engine (`grip_graphics/`):** Zero-dependency Python package validating strict Pydantic v2 JSON specs and rendering deterministic theme-aware SVGs.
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

Open `http://127.0.0.1:8000` (API docs at `/docs`). Copy `.env.example` to `.env` if you want custom secrets or BYOK encryption keys.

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
