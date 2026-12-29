# GripC0re — Rewards Economy & Commercial Sustainability

## Dual Progression Model

### 1. XP (Experience & Reputation) — *Non-redeemable*
- Earned only for verified, valuable engineering work:
  - Approved engineering investigation: **`+150 XP`**
  - Completed quest: **quest-defined (`+120` to `+180 XP`)**
  - Verified primary research reference: **`+35 XP`**
  - Submitted new problem dossier: **`+40 XP`**
  - Peer technical review: **`+25 XP`**
  - Sourced signal card: **`+10 XP`**
  - Achievement bonuses: **`+15` to `+60 XP`**
- Determines progression level (`Lv 1 Observer` → `Lv 8 Atlas Architect`), leaderboard standing (global + domain-specific), and community trust.

### 2. GP (Grip Points) — *Redeemable platform currency*
- Earned alongside verified actions (`+5` to `+75 GP` per action).
- Redeemable inside the Reward Marketplace for non-cash perks (cosmetic frames, curated reading packs, priority moderation review slots, seasonal teardown events).
- **No monetary conversion rate is promised.** Any real-world prize or cash-funded bounty must be separately sponsored, funded, and legally reviewed.

## Anti-Abuse & Ledger Guarantees
- Server-authoritative only — zero frontend point awards.
- Immutable `xptransaction` and `gptransaction` ledgers; balances are always computed by summing ledger rows.
- Every reward and redemption enforces a unique `idempotency_key` preventing replay/double-spend.
- Self-review is blocked server-side (`400 Bad Request`).
- Low-effort actions (page views, clicks, likes) earn **0 XP / 0 GP**.
- Corrections use compensating negative rows, logged in `auditlog`.

## Commercial Model (Pre-Payment Blueprint)
> Payment checkout is intentionally **not** built until the commercial model is validated.

- **Free Tier:** Account, Atlas discovery, public investigations, basic contributions, BYOK AI integrations, quests & rewards.
- **Premium Tier (Proposed):** Advanced graph exploration, private team research workspaces, bulk citation/BibTeX exports, historical analytics — **never** grants higher reputation/XP than earned work.
- **Partner Revenue (Proposed):** Sponsored engineering challenges (clearly labeled, verified against the same epistemic rules), educational lab workspaces, optional opt-in hosted AI usage alongside BYOK.
