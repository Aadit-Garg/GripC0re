# GripC0re — Security Architecture

## Implemented Controls (`v0.3.0`)

1. **Password Hashing:** `bcrypt` (cost factor 12) via [`security.py`](security.py). Plaintext passwords are never stored or logged.
2. **Sessions:** Cryptographically random 256-bit tokens (`secrets.token_urlsafe(32)`). Only **SHA-256 hashes** are persisted in `usersession`. Delivered via **HTTP-only, SameSite=Lax cookies** (with `Secure` controlled by `COOKIE_SECURE` / `GRIPC0RE_ENV=production`). Sessions expire and can be listed/revoked individually; password reset revokes all active sessions.
3. **Email Verification & Password Reset:** Hashed one-time tokens in `authtoken` with expiration and `used_at` single-use enforcement. Local dev uses a transparent `devemailoutbox` (`GRIPC0RE_DEV_EMAIL_OUTBOX=true`); set `false` in production when SMTP is connected.
4. **Centralized RBAC:** Defined in `security.ROLE_PERMISSIONS` (`guest`, `member`, `contributor`, `moderator`, `admin`). All role checks run server-side; client-supplied roles are ignored on signup.
5. **BYOK Encryption at Rest:** Fernet symmetric encryption (`cryptography`) with master key kept strictly outside the database (`BYOK_ENCRYPTION_KEY`). Only masked identifiers (`AIza••••1234`) ever leave the server. Error messages are scrubbed via `sanitize_error_message()` before storage or response.
6. **Rate Limiting:** Thread-safe sliding-window rate limits on auth and BYOK endpoints (`429 Too Many Requests`).
7. **Input & Output Safety:** Strict Pydantic/SQLModel validation, `http`/`https`-only URL enforcement, `esc()` HTML escaping on all frontend templates, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`.
8. **Ledger & Anti-Abuse Integrity:** Immutable XP/GP tables with unique `idempotency_key` constraints; atomic redemption checks; self-review blocked; admin/mod operations logged in `auditlog`.

## Promoting an Admin Account (No Hardcoded Backdoors)

GripC0re never seeds a hardcoded admin password. After registering your own account:

```powershell
.\venv\Scripts\python.exe -c "from sqlmodel import Session, select; import database; from models import User; s=Session(database.engine); u=s.exec(select(User).where(User.username=='YOUR_USERNAME')).first(); u.role='admin'; s.add(u); s.commit(); print('Promoted:', u.username, u.role)"
```

## Production Pre-Launch Checklist
- Set strong random `JWT_SECRET_KEY` and dedicated `BYOK_ENCRYPTION_KEY` in a managed secrets store.
- Set `GRIPC0RE_ENV=production`, `COOKIE_SECURE=true`, `GRIPC0RE_DEV_EMAIL_OUTBOX=false`.
- Move rate limiting to Redis/edge proxy and migrate SQLite to PostgreSQL.
- Wire real SMTP for verification/reset emails and configure Google/GitHub OAuth credentials if desired.
- Add optional TOTP MFA and CSRF token double-submit for cross-origin setups.
