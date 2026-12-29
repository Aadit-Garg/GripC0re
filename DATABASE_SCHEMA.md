# GripC0re — Database Schema (`v0.3.0`)

Single SQLite database (`database.db` by default; configurable via `DATABASE_URL`). Foreign keys enforced via `PRAGMA foreign_keys=ON`.

## Table Groups

### Identity, Auth & RBAC
- `user` — `id`, `username` (UK), `email` (UK), `hashed_password`, `role` (`guest`/`member`/`contributor`/`moderator`/`admin`), `is_active`, `is_suspended`, `email_verified`, `created_at`, `last_login_at` *(legacy `API_key`/`API_provider` columns retained non-destructively)*
- `userprofile` — `user_id` (FK, UK), `display_name`, `bio`, `interests` (JSON), `expertise` (JSON), `links` (JSON), `streak_days`, `last_contribution_date`
- `usersession` — `user_id` (FK), `token_hash` (UK, SHA-256), `user_agent`, `ip_address`, `created_at`, `expires_at`, `revoked_at`
- `authtoken` — `user_id` (FK), `purpose` (`email_verify`/`password_reset`), `token_hash` (UK, SHA-256), `expires_at`, `used_at`
- `devemailoutbox` — Local-dev-only email token preview table (disabled when `GRIPC0RE_DEV_EMAIL_OUTBOX=false`)

### Discovery Engine & Problem Atlas
- `engineeringproblem` — `slug` (UK), `title`, `domain`, `subdomains` (JSON), `statement`, `background`, `why_it_matters`, `known_limitations` (JSON), `open_questions` (JSON), `epistemic_status`, `scope_level`, `status`, `is_featured`, `author_user_id`
- `problemapproach` — `problem_id` (FK), `name`, `summary`, `maturity`, `strengths` (JSON), `limitations` (JSON), `source_url`
- `researchreference` — `problem_id` (FK), `submitted_by_user_id` (FK), `title`, `source_type`, `authors_or_org`, `year`, `identifier`, `url`, `verification_status`, `epistemic_status`, `note`
- `experimentpath` — `problem_id` (FK), `title`, `objective`, `effort_estimate`, `hardware_requirements` (JSON), `software_requirements` (JSON), `methodology`, `success_metric`, `risk_or_failure_mode`
- `feeditem` — Signal cards (`friction`, `bridge`, `deep_dive`, `opportunity`) linked optionally to `engineeringproblem`
- `problemconnection` — Directed cross-domain links (`source_problem_id`, `target_problem_id`, `relationship_type`, `rationale`, `shared_concept`)
- `tray` / `trayitem` — User-owned saved problem collections with per-item investigation notes

### Investigations & Reviews
- `investigation` — Structured technical lab logs (`objective`, `hypothesis`, `methodology`, `tools_components`, `implementation`, `results`, `failures`, `observations`, `references`, `conclusions`, `future_possibilities`, `status`, `reviewed_by_user_id`)
- `contributionreview` — `investigation_id` (FK), `reviewer_user_id` (FK), `decision`, `technical_accuracy` (1–5), `reproducibility` (1–5), `comment`

### Gamification & Immutable Reward Ledgers
- `xptransaction` — Immutable XP ledger (`user_id`, `amount`, `source_action`, `reason`, `domain`, `idempotency_key` UK, `actor_user_id`)
- `gptransaction` — Immutable GP ledger (`user_id`, `amount`, `source_action`, `reason`, `idempotency_key` UK, `actor_user_id`)
- `achievement` / `userachievement` — Criteria-based unlockables (unique per `user_id + achievement_id`)
- `quest` / `questprogress` — Curated & seasonal quests (unique submission per `quest_id + user_id`)
- `rewarditem` / `redemption` — Configurable marketplace catalogue & atomic redemptions (`idempotency_key` UK, linked `gp_transaction_id`)

### BYOK AI Integration
- `providercredential` — Encrypted API keys only (`encrypted_api_key`, `key_mask`, `preferred_model`, `status`, `last_validated_at`, `last_error`, unique per `user_id + provider`)
- `aiusagerecord` — `user_id`, `provider`, `model`, `task_type`, `input_tokens`, `output_tokens`, `estimated_cost_usd`, `latency_ms`, `status`, sanitized `error_message`

### Moderation & Governance
- `report` — User reports targeting problems, investigations, references, signals, or users
- `auditlog` — Append-only audit trail for auth events, role changes, moderation decisions, key updates, and reward configuration
