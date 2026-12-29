"""
Security primitives for GripC0re:
- bcrypt password hashing
- Cryptographically random session & auth tokens (stored SHA-256 hashed in DB)
- Fernet encryption at rest for BYOK provider API keys (master secret outside DB)
- Safe key masking & log-safe error sanitization
- Centralized RBAC role/permission matrix
- Lightweight thread-safe sliding-window rate limiter
"""

import base64
import hashlib
import logging
import re
import secrets
import threading
import time
from collections import defaultdict, deque
from typing import Optional

import bcrypt
from cryptography.fernet import Fernet, InvalidToken

import config

logger = logging.getLogger("gripc0re.security")

# ── Password Hashing ─────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


# ── Session / Auth Tokens ────────────────────────────────────────────────────

def generate_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


# ── BYOK Encryption at Rest (Fernet) ─────────────────────────────────────────

_ephemeral_dev_key: Optional[bytes] = None
_fernet_lock = threading.Lock()


def _get_fernet() -> Fernet:
    global _ephemeral_dev_key
    raw = config.BYOK_ENCRYPTION_KEY.strip()
    if raw:
        return Fernet(raw.encode("utf-8"))

    # Derive a deterministic Fernet key from JWT_SECRET_KEY if present (outside DB)
    if config.JWT_SECRET_KEY:
        digest = hashlib.sha256(f"gripc0re-byok:{config.JWT_SECRET_KEY}".encode("utf-8")).digest()
        derived = base64.urlsafe_b64encode(digest)
        if config.IS_PROD:
            logger.warning("BYOK_ENCRYPTION_KEY is not set; using key derived from JWT_SECRET_KEY. Set a dedicated key in production.")
        return Fernet(derived)

    if config.IS_PROD:
        raise RuntimeError("BYOK_ENCRYPTION_KEY must be set in production.")

    with _fernet_lock:
        if _ephemeral_dev_key is None:
            _ephemeral_dev_key = Fernet.generate_key()
            logger.warning("Generated ephemeral dev BYOK key (set BYOK_ENCRYPTION_KEY in .env for persistence across restarts).")
        return Fernet(_ephemeral_dev_key)


def encrypt_api_key(plaintext: str) -> str:
    return _get_fernet().encrypt(plaintext.strip().encode("utf-8")).decode("utf-8")


def decrypt_api_key(ciphertext: str) -> str:
    try:
        return _get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Stored credential could not be decrypted with the current master key.") from exc


def mask_api_key(plaintext: str) -> str:
    clean = plaintext.strip()
    if len(clean) <= 8:
        return "••••" + clean[-2:]
    return f"{clean[:4]}••••{clean[-4:]}"


_KEY_LIKE_RE = re.compile(r"(sk-[A-Za-z0-9_\-]{12,}|AIza[A-Za-z0-9_\-]{16,}|sk-ant-[A-Za-z0-9_\-]{12,}|sk-or-[A-Za-z0-9_\-]{12,})")


def sanitize_error_message(message: str, secret_hint: Optional[str] = None) -> str:
    """Ensure API keys never leak into logs, usage records, or HTTP errors."""
    out = str(message or "")
    if secret_hint and len(secret_hint) >= 6:
        out = out.replace(secret_hint, "[REDACTED]")
    out = _KEY_LIKE_RE.sub("[REDACTED_KEY]", out)
    return out[:360]


# ── Centralized RBAC Matrix ──────────────────────────────────────────────────

ROLE_HIERARCHY = {
    "guest": 0,
    "member": 1,
    "contributor": 2,
    "moderator": 3,
    "admin": 4,
}

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "guest": {"read:public"},
    "member": {
        "read:public",
        "write:tray",
        "write:problem",
        "write:signal",
        "write:reference",
        "write:investigation",
        "write:report",
        "use:byok",
        "redeem:reward",
    },
    "contributor": {
        "read:public",
        "write:tray",
        "write:problem",
        "write:signal",
        "write:reference",
        "write:investigation",
        "write:report",
        "write:review",
        "use:byok",
        "redeem:reward",
    },
    "moderator": {
        "read:public",
        "write:tray",
        "write:problem",
        "write:signal",
        "write:reference",
        "write:investigation",
        "write:report",
        "write:review",
        "use:byok",
        "redeem:reward",
        "moderate:queue",
        "moderate:verify_reference",
        "moderate:reports",
    },
    "admin": {
        "read:public",
        "write:tray",
        "write:problem",
        "write:signal",
        "write:reference",
        "write:investigation",
        "write:report",
        "write:review",
        "use:byok",
        "redeem:reward",
        "moderate:queue",
        "moderate:verify_reference",
        "moderate:reports",
        "admin:users",
        "admin:roles",
        "admin:rewards",
        "admin:quests",
        "admin:audit",
        "admin:config",
    },
}


def has_permission(role: str, permission: str) -> bool:
    perms = ROLE_PERMISSIONS.get(role or "guest", ROLE_PERMISSIONS["guest"])
    return permission in perms


# ── Sliding-Window In-Memory Rate Limiter ────────────────────────────────────

class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, max_requests: int, window_seconds: int) -> bool:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._hits[key]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= max_requests:
                return False
            q.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = RateLimiter()
