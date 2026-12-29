import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "database.db"

APP_VERSION = "0.5.0"
APP_TITLE = "GripC0re — Engineering Discovery Ecosystem"
ENV = os.getenv("GRIPC0RE_ENV", "development").lower()
IS_PROD = ENV == "production"

# Dossier Editorial Limits (configurable)
DOSSIER_WORD_TARGET_MIN = int(os.getenv("DOSSIER_WORD_TARGET_MIN", "400"))
DOSSIER_WORD_TARGET_MAX = int(os.getenv("DOSSIER_WORD_TARGET_MAX", "700"))
DOSSIER_WORD_HARD_MAX = int(os.getenv("DOSSIER_WORD_HARD_MAX", "800"))
DOSSIER_SUMMARY_MAX_WORDS = int(os.getenv("DOSSIER_SUMMARY_MAX_WORDS", "80"))

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH.as_posix()}")
SQL_ECHO = os.getenv("SQL_ECHO", "false").lower() in ("1", "true", "yes")
AUTO_SEED = os.getenv("GRIPC0RE_AUTO_SEED", "true").lower() in ("1", "true", "yes")

# Sessions & Cookies
SESSION_COOKIE_NAME = os.getenv("SESSION_COOKIE_NAME", "gripc0re_session")
SESSION_TTL_HOURS = int(os.getenv("SESSION_TTL_HOURS", "168"))  # 7 days
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true" if IS_PROD else "false").lower() in ("1", "true", "yes")
COOKIE_SAMESITE = os.getenv("COOKIE_SAMESITE", "lax")

# Secrets (kept outside database)
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")
BYOK_ENCRYPTION_KEY = os.getenv("BYOK_ENCRYPTION_KEY", "")

# Dev email outbox: when no SMTP provider is configured in local dev,
# verification & reset links are stored transparently in a dev endpoint.
DEV_EMAIL_OUTBOX = os.getenv("GRIPC0RE_DEV_EMAIL_OUTBOX", "false" if IS_PROD else "true").lower() in ("1", "true", "yes")

# Optional OAuth providers (never faked — disabled unless credentials are set)
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
GITHUB_CLIENT_ID = os.getenv("GITHUB_CLIENT_ID", "")
GITHUB_CLIENT_SECRET = os.getenv("GITHUB_CLIENT_SECRET", "")
OAUTH_REDIRECT_BASE = os.getenv("OAUTH_REDIRECT_BASE", "http://127.0.0.1:8000")

# Rate limits (requests per window seconds)
AUTH_RATE_LIMIT_MAX = int(os.getenv("AUTH_RATE_LIMIT_MAX", "20"))
AUTH_RATE_LIMIT_WINDOW_S = int(os.getenv("AUTH_RATE_LIMIT_WINDOW_S", "60"))
AI_RATE_LIMIT_MAX = int(os.getenv("AI_RATE_LIMIT_MAX", "15"))
AI_RATE_LIMIT_WINDOW_S = int(os.getenv("AI_RATE_LIMIT_WINDOW_S", "60"))

# Reward Economy Rule Defaults (server-authoritative)
REWARD_RULES = {
    "investigation_approved": {"xp": 150, "gp": 60, "reason": "Approved engineering investigation"},
    "reference_verified": {"xp": 35, "gp": 15, "reason": "Verified primary research reference"},
    "peer_review_submitted": {"xp": 25, "gp": 10, "reason": "Completed peer technical review"},
    "problem_submitted": {"xp": 40, "gp": 15, "reason": "Submitted new problem dossier"},
    "signal_submitted": {"xp": 10, "gp": 5, "reason": "Submitted sourced signal card"},
}
