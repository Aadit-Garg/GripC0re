# GripC0re — Current State & Engineering Snapshot

> **Version:** `0.5.0`
> **Snapshot Date:** `2026-12-30`
m`/docs`)
> **Database:** SQLite (`database.db` — **28 tables**, non-destructively preserved)

This document is an accurate, evidence-based audit of **what actually exists, works, is verified, and still remains deferred** in GripC0re `v0.5.0`.

---

## 1. Executive Summary

GripC0re `v0.5.0` simplifies the product experience around **Hero vs. Professional** progressive disclosure and completes the codebase modularisation:

- **3-Tab Primary Navigation:** **`Explore · Workbench · Challenges`** (`Map` removed from primary discovery; **Connected problems** stays inside every dossier).
- **Top-Right Avatar Controls:** Guests browse **Explore**, **Visual Dossiers**, **Spark Deck**, and **Challenges** with zero login walls. Signed-in users get a compact `Lv · GP` pill + Avatar menu (`Profile`, `Settings & BYOK`, `Theme`, `Motion`, role-gated `Moderation / Admin`, `Sign out`).
- **GripGraphics Studio Visual Form Builder:** Form-driven editors (add/edit/reorder/remove rows) for **all 6 `grip_graphics` templates** + bidirectional collapsible **`Advanced: Edit Raw JSON`** panel + **Light Paper / Dark Obsidian** preview canvas toggle + one-click **`.svg` export** + integrated **Dossier Publisher** enforcing the `800`-word hard cap.
- **Modular Backend (`routers/`):** Split `routes.py` (75 KB) into 8 focused domain routers + `common.py`; `routes.py` remains a thin re-export.
- **Zero-Build Frontend (`static/js/`):** Split `static/app.js` (126 KB) into 16 native ES modules with deduplicated `static/style.css` and `static/motion.css`.
- **Unused Legacy Cleanup:** Removed 0-byte stubs (`services/gemini_service.py`, `services/scraper_service.py`, `templates/index.py`) and obsolete `static/app.js`.

---

## 2. Live Database State (`database.db` — 28 tables, preserved)

| Table | Rows | Notes |
|---|---:|---|
| `engineeringproblem` | 6 | Verified Electronics × CS problems |
| `dossiervisual` | 7 | Embedded `grip_graphics` SVGs across all 6 dossiers |
| `user` | 2 | `string` (`member`) + local `admin` (`admin`) |
| `xptransaction` | 3 | Live immutable XP ledger entries |
| `gptransaction` | 5 | Live immutable GP ledger entries |
| `questprogress` | 1 | Live quest submission/review |
| `redemption` | 2 | Live marketplace redemptions |
| `userachievement` | 2 | Live unlocked achievements |

*(All 28 tables, seeded references, approaches, signals, connections, quests, rewards, and starter tray are intact.)*

---

## 3. Verification Status (`v0.5.0`)

| Check | Result |
|---|---|
| `python -m unittest discover -s tests -v` | **9/9 PASSED** (`test_api.py`: 6/6, `test_graphics.py`: 3/3) |
| `node --check` (`static/icons.js` + `static/js/**/*.js`) | **17/17 PASSED** (0 errors) |
| `database.db` integrity | **28 tables**, 6 problems, 7 visuals, 2 users, all ledger rows intact |
| Live HTTP smoke checks (`127.0.0.1:8000`) | **All 200 OK** (`/`, `?v=0.5.0` assets, ES modules, `/api/health` `0.5.0`, `/api/problems`, `/api/graphics/templates`, `/api/quests`) |
| Auth protection checks | **401 enforced** on `/api/admin/queue`, `/api/byok/credentials`, `/api/users` |

---

## 4. Quick Local Commands

```powershell
# Start server
.\venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000

# Run full test suite
.\venv\Scripts\python.exe -m unittest discover -s tests -v

# Syntax-check all JS modules
node --check static\icons.js; Get-ChildItem -Path static\js -Recurse -Filter "*.js" | ForEach-Object { node --check $_.FullName }
```

---

## 5. Deferred / Next Moves
- **OAuth (Google/GitHub) & SMTP email:** Requires production credentials in `.env` (dev uses honest disabled OAuth buttons + `DevEmailOutbox`).
- **Live BYOK smoke call:** Connect a real Gemini/OpenAI/Anthropic/OpenRouter key in **Settings → AI Integrations**.
- **Grow verified dossier corpus:** Add 10–15 more 400–700 word Electronics × CS dossiers with embedded `grip_graphics` diagrams before re-introducing an abstract graph view.
- **Production hardening before public hosting:** PostgreSQL + Alembic, Redis rate limiter, dedicated `BYOK_ENCRYPTION_KEY` / `JWT_SECRET_KEY`, `COOKIE_SECURE=true`, `GRIPC0RE_DEV_EMAIL_OUTBOX=false`, rotate local dev admin password.
