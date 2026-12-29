from datetime import datetime
from typing import Optional
from urllib.parse import urlparse

from pydantic import field_validator
from sqlmodel import Field, SQLModel

from models import (
    ApiProvider,
    CardType,
    EpistemicStatus,
    ProblemStatus,
    ScopeLevel,
    SourceType,
    UserRole,
)


def validate_safe_url(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("URL must be a valid http:// or https:// address.")
    return cleaned


# ── Auth & Identity Schemas ──────────────────────────────────────────────────

class RegisterRequest(SQLModel):
    username: str = Field(min_length=2, max_length=32)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username")
    @classmethod
    def _check_username(cls, v: str) -> str:
        import re
        if not re.match(r"^[a-zA-Z0-9_\-]+$", v):
            raise ValueError("Username may only contain letters, numbers, underscores, and hyphens.")
        return v


class LoginRequest(SQLModel):
    email_or_username: str = Field(min_length=2, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class VerifyEmailRequest(SQLModel):
    token: str = Field(min_length=10, max_length=200)


class ForgotPasswordRequest(SQLModel):
    email: str = Field(min_length=5, max_length=254)


class ResetPasswordRequest(SQLModel):
    token: str = Field(min_length=10, max_length=200)
    new_password: str = Field(min_length=8, max_length=128)


class UserCreate(SQLModel):
    """Legacy-compatible registration schema (never allows client to set role)."""
    username: str = Field(min_length=2, max_length=64)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=128)
    API_key: Optional[str] = None
    API_provider: Optional[str] = None


class UserRead(SQLModel):
    """Safe user representation — NEVER exposes hashed_password or raw API keys."""
    id: int
    username: str
    email: str
    role: str = UserRole.MEMBER.value
    email_verified: bool = False
    is_suspended: bool = False
    has_api_key: bool = False
    API_provider: Optional[str] = None
    created_at: Optional[datetime] = None


class ProfileUpdateRequest(SQLModel):
    display_name: Optional[str] = Field(default=None, max_length=80)
    bio: Optional[str] = Field(default=None, max_length=600)
    interests: Optional[list[str]] = None
    expertise: Optional[list[str]] = None
    links: Optional[list[str]] = None
    preferred_scope: Optional[str] = Field(default=None, max_length=32)
    goal: Optional[str] = Field(default=None, max_length=32)


class OnboardingRequest(SQLModel):
    interests: list[str] = Field(default_factory=list)
    preferred_scope: Optional[str] = Field(default=None, max_length=32)
    goal: str = Field(default="", max_length=32)
    skipped: bool = False


# ── Atlas & Discovery Schemas ────────────────────────────────────────────────

class ApproachRead(SQLModel):
    id: int
    name: str
    summary: str
    maturity: str
    strengths: list[str]
    limitations: list[str]
    source_url: Optional[str] = None


class ReferenceCreate(SQLModel):
    title: str = Field(min_length=3, max_length=240)
    source_type: SourceType = SourceType.DOCS
    authors_or_org: str = Field(min_length=2, max_length=200)
    year: Optional[int] = Field(default=None, ge=1950, le=2100)
    identifier: Optional[str] = Field(default=None, max_length=120)
    url: str = Field(min_length=8, max_length=1000)
    epistemic_status: EpistemicStatus = EpistemicStatus.UNVERIFIED
    note: str = Field(default="", max_length=800)

    @field_validator("url")
    @classmethod
    def _check_url(cls, v: str) -> str:
        res = validate_safe_url(v)
        if not res:
            raise ValueError("A valid http(s) URL is required.")
        return res


class ReferenceRead(SQLModel):
    id: int
    problem_id: int
    title: str
    source_type: str
    authors_or_org: str
    year: Optional[int] = None
    identifier: Optional[str] = None
    url: str
    verification_status: str
    epistemic_status: str
    note: str


class ExperimentCreate(SQLModel):
    title: str = Field(min_length=3, max_length=200)
    objective: str = Field(min_length=5, max_length=600)
    effort_estimate: str = Field(min_length=2, max_length=60)
    hardware_requirements: list[str] = Field(default_factory=list)
    software_requirements: list[str] = Field(default_factory=list)
    methodology: str = Field(min_length=10, max_length=2000)
    success_metric: str = Field(min_length=5, max_length=500)
    risk_or_failure_mode: str = Field(default="", max_length=600)


class ExperimentRead(SQLModel):
    id: int
    problem_id: int
    title: str
    objective: str
    effort_estimate: str
    hardware_requirements: list[str]
    software_requirements: list[str]
    methodology: str
    success_metric: str
    risk_or_failure_mode: str


class SignalCreate(SQLModel):
    problem_slug: Optional[str] = None
    title: str = Field(min_length=3, max_length=180)
    card_type: CardType
    domain: str = Field(default="Embedded Systems", min_length=2, max_length=80)
    source_url: str = Field(min_length=8, max_length=1000)
    content_snippet: str = Field(min_length=10, max_length=600)
    highlight_terms: list[str] = Field(default_factory=list)
    epistemic_status: EpistemicStatus = EpistemicStatus.UNVERIFIED
    effort_tag: Optional[str] = Field(default=None, max_length=40)

    @field_validator("source_url")
    @classmethod
    def _check_url(cls, v: str) -> str:
        res = validate_safe_url(v)
        if not res:
            raise ValueError("A valid http(s) URL is required.")
        return res


class SignalRead(SQLModel):
    id: int
    problem_id: Optional[int] = None
    problem_slug: Optional[str] = None
    problem_title: Optional[str] = None
    title: str
    card_type: str
    domain: str
    source_url: str
    content_snippet: str
    highlight_terms: list[str] = Field(default_factory=list)
    epistemic_status: str
    effort_tag: Optional[str] = None
    created_at: Optional[datetime] = None


class ConnectionItemRead(SQLModel):
    id: int
    direction: str
    relationship_type: str
    rationale: str
    shared_concept: str
    related_slug: str
    related_title: str
    related_domain: str


class ProblemCreate(SQLModel):
    title: str = Field(min_length=4, max_length=180)
    domain: str = Field(min_length=2, max_length=80)
    subdomains: list[str] = Field(default_factory=list)
    statement: str = Field(min_length=12, max_length=800)
    background: str = Field(min_length=12, max_length=8000)
    why_it_matters: str = Field(min_length=12, max_length=1500)
    known_limitations: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    epistemic_status: EpistemicStatus = EpistemicStatus.HYPOTHESIS
    scope_level: ScopeLevel = ScopeLevel.TARGETED
    status: ProblemStatus = ProblemStatus.OPEN


class ProblemSummaryRead(SQLModel):
    id: int
    slug: str
    title: str
    domain: str
    subdomains: list[str]
    statement: str
    epistemic_status: str
    scope_level: str
    status: str
    is_featured: bool
    reference_count: int = 0
    verified_reference_count: int = 0
    experiment_count: int = 0
    signal_count: int = 0
    connection_count: int = 0
    signal_types: list[str] = Field(default_factory=list)
    primary_open_question: Optional[str] = None
    updated_at: datetime


class DossierVisualCreate(SQLModel):
    placement: str = Field(default="how_it_works")
    spec: dict

    @field_validator("placement")
    @classmethod
    def _check_placement(cls, v: str) -> str:
        if v not in ("overview", "how_it_works", "technical_insight"):
            raise ValueError("Placement must be overview, how_it_works, or technical_insight.")
        return v


class DossierVisualRead(SQLModel):
    id: int
    placement: str
    spec_json: dict
    svg: str
    order_index: int = 0


class GraphicsPreviewRequest(SQLModel):
    spec: dict


class ProblemDetailRead(ProblemSummaryRead):
    background: str
    why_it_matters: str
    known_limitations: list[str]
    open_questions: list[str]
    word_count: int = 0
    word_hard_max: int = 800
    created_at: datetime
    visuals: list[DossierVisualRead] = Field(default_factory=list)
    approaches: list[ApproachRead] = Field(default_factory=list)
    references: list[ReferenceRead] = Field(default_factory=list)
    experiments: list[ExperimentRead] = Field(default_factory=list)
    signals: list[SignalRead] = Field(default_factory=list)
    connections: list[ConnectionItemRead] = Field(default_factory=list)


# ── Investigations & Reviews ─────────────────────────────────────────────────

class InvestigationCreate(SQLModel):
    problem_slug: Optional[str] = None
    title: str = Field(min_length=4, max_length=180)
    domain: str = Field(min_length=2, max_length=80)
    objective: str = Field(min_length=10, max_length=1000)
    hypothesis: str = Field(default="", max_length=1000)
    methodology: str = Field(min_length=10, max_length=3000)
    tools_components: list[str] = Field(default_factory=list)
    implementation: str = Field(default="", max_length=4000)
    results: str = Field(default="", max_length=3000)
    failures: str = Field(default="", max_length=2000)
    observations: str = Field(default="", max_length=2000)
    references: list[str] = Field(default_factory=list)
    conclusions: str = Field(default="", max_length=2000)
    future_possibilities: str = Field(default="", max_length=1500)
    submit_for_review: bool = False


class ReviewCreate(SQLModel):
    decision: str
    technical_accuracy: int = Field(default=3, ge=1, le=5)
    reproducibility: int = Field(default=3, ge=1, le=5)
    comment: str = Field(default="", max_length=1500)

    @field_validator("decision")
    @classmethod
    def _check_decision(cls, v: str) -> str:
        if v not in ("approve", "request_changes", "reject", "comment"):
            raise ValueError("Invalid review decision.")
        return v


# ── Trays ────────────────────────────────────────────────────────────────────

class TrayCreate(SQLModel):
    name: str = Field(min_length=1, max_length=80)
    description: Optional[str] = Field(default="", max_length=280)


class TrayUpdate(SQLModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    description: Optional[str] = Field(default=None, max_length=280)


class TrayItemCreate(SQLModel):
    problem_slug: str
    note: str = Field(default="", max_length=600)


class TrayItemUpdate(SQLModel):
    note: str = Field(default="", max_length=600)


class TrayItemRead(SQLModel):
    id: int
    tray_id: int
    problem_id: int
    problem_slug: str
    problem_title: str
    domain: str
    epistemic_status: str
    scope_level: str
    note: str
    added_at: datetime


class TrayRead(SQLModel):
    id: int
    name: str
    description: str
    user_id: Optional[int] = None
    created_at: Optional[datetime] = None
    items: list[TrayItemRead] = Field(default_factory=list)


# ── Quests, Rewards & Reports ────────────────────────────────────────────────

class QuestSubmitRequest(SQLModel):
    evidence_url: str = Field(min_length=8, max_length=1000)
    notes: str = Field(default="", max_length=1000)

    @field_validator("evidence_url")
    @classmethod
    def _check_url(cls, v: str) -> str:
        res = validate_safe_url(v)
        if not res:
            raise ValueError("A valid http(s) evidence URL is required.")
        return res


class QuestCreateRequest(SQLModel):
    title: str = Field(min_length=4, max_length=180)
    description: str = Field(min_length=10, max_length=1500)
    domain: str = Field(min_length=2, max_length=80)
    difficulty: str = Field(default="intermediate")
    requirements: str = Field(min_length=5, max_length=1000)
    verification_condition: str = Field(min_length=5, max_length=800)
    xp_reward: int = Field(default=100, ge=10, le=2000)
    gp_reward: int = Field(default=40, ge=0, le=1000)
    is_seasonal: bool = False
    deadline_label: Optional[str] = Field(default=None, max_length=60)

    @field_validator("difficulty")
    @classmethod
    def _check_diff(cls, v: str) -> str:
        if v not in ("beginner", "intermediate", "advanced"):
            raise ValueError("Invalid difficulty.")
        return v


class RewardCreateRequest(SQLModel):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=5, max_length=600)
    category: str = Field(default="feature")
    gp_cost: int = Field(ge=1, le=100000)
    stock: Optional[int] = Field(default=None, ge=0)

    @field_validator("category")
    @classmethod
    def _check_cat(cls, v: str) -> str:
        if v not in ("feature", "cosmetic", "resource", "badge", "event"):
            raise ValueError("Invalid reward category.")
        return v


class RedeemRequest(SQLModel):
    idempotency_key: str = Field(min_length=6, max_length=120)


class ReportCreateRequest(SQLModel):
    target_type: str
    target_id: str = Field(min_length=1, max_length=120)
    reason: str = Field(min_length=3, max_length=120)
    details: str = Field(default="", max_length=1200)

    @field_validator("target_type")
    @classmethod
    def _check_target(cls, v: str) -> str:
        if v not in ("problem", "investigation", "reference", "signal", "user"):
            raise ValueError("Invalid target_type.")
        return v


class ModerationActionRequest(SQLModel):
    decision: str
    note: str = Field(default="", max_length=1000)

    @field_validator("decision")
    @classmethod
    def _check_mod_dec(cls, v: str) -> str:
        if v not in ("approve", "reject", "request_changes", "resolve", "dismiss"):
            raise ValueError("Invalid moderation decision.")
        return v


class RoleUpdateRequest(SQLModel):
    role: UserRole


# ── BYOK AI Schemas ──────────────────────────────────────────────────────────

class BYOKSaveRequest(SQLModel):
    provider: ApiProvider
    api_key: str = Field(min_length=8, max_length=400)
    preferred_model: Optional[str] = Field(default=None, max_length=120)


class BYOKAssistRequest(SQLModel):
    provider: ApiProvider
    task_type: str
    prompt: str = Field(min_length=8, max_length=6000)
    model_override: Optional[str] = Field(default=None, max_length=120)
    problem_slug: Optional[str] = None

    @field_validator("task_type")
    @classmethod
    def _check_task(cls, v: str) -> str:
        if v not in ("explain", "gap_analysis", "plan_experiment", "summarize"):
            raise ValueError("Invalid task_type.")
        return v
