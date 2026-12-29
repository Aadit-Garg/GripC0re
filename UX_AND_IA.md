# GripC0re — UX Audit, Navigation & Information Architecture

> **Version:** `0.5.0` — Hero vs. Professional Architecture & 3-Tab Simplification

## 1. Product Hierarchy: Progressive Disclosure

| Tier | Purpose | Surfaces |
|---|---|---|
| **Hero Products** (Zero login walls, instant hook) | Turn curiosity into a 3-minute reading or action loop | **Visual Dossiers** (400–700w target, 800w cap + `grip_graphics` SVGs), **Spark Deck** (3D swipeable signal deck), **Weekend Quests** (verifiable XP/GP tasks) |
| **Professional Products** (Contextual depth) | Power tools tucked cleanly until needed | **GripGraphics Studio** (form-driven diagram builder + standalone `.svg` export + Dossier Publisher), **BYOK Research Workbench** (Trays, Lab Investigations, encrypted AI assistant), **Verified Engineering Ledger** (peer review, immutable XP/GP ledgers, moderation) |

## 2. Primary Navigation (5 Tabs → 3 Tabs)

```text
GripC0re Header (3 primary destinations)
├── Explore          (#/explore)        — Hero Hub: Visual Dossiers | Signals | Spark Deck
├── Workbench        (#/workbench)      — Pro Workspace: Trays | Investigations | Graphics Studio | AI Research
└── Challenges       (#/challenges)     — Quests | Marketplace | Leaderboard | Ledger & Badges

Top-Right Controls
├── Guest: Theme Toggle · Sign In · Get Started
└── Signed-In: [Lv · GP Pill] · Avatar Dropdown
      ├── Profile            (#/profile/<username>)
      ├── Settings & BYOK    (#/settings)
      ├── Theme (Paper/Dark) & Motion (On/Reduced)
      ├── Moderation / Admin (#/admin — moderator/admin roles only)
      └── Sign out
```

## 3. Removed & Consolidated Elements
- **`Map` tab removed** from primary discovery (at 6–15 dossiers an abstract node map adds noise). **Connected problems** remains inside every dossier view.
- **One obvious Next Step** bar at the bottom of every Dossier:
  - **Hero Path (Primary):** `Take Related Quest`
  - **Pro Path (Secondary):** `Start Investigation` (pre-links the dossier slug into the Workbench composer)
- **Legacy hash route compatibility:** `#/discover`, `#/dossiers`, `#/dossiers/new`, `#/signals`, `#/connections`, `#/spark`, `#/submit`, `#/trays`, `#/investigations`, `#/quests`, `#/profile`, `#/settings`, `#/admin`, and `#/problems/<slug>` all resolve cleanly to their canonical views.
