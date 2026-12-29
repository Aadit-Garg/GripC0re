from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from sqlalchemy import JSON, Column, UniqueConstraint
from sqlmodel import Field, Relationship, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ── Enums ────────────────────────────────────────────────────────────────────

class UserRole(str, Enum):
    GUEST = "guest"
    MEMBER = "member"
    CONTRIBUTOR = "contributor"
    MODERATOR = "moderator"
    ADMIN = "admin"


class ApiProvider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"
    OPENROUTER = "openrouter"


class CardType(str, Enum):
    FRICTION = "friction"
    BRIDGE = "bridge"
    DEEP_DIVE = "deep_dive"
    OPPORTUNITY = "opportunity"


class EpistemicStatus(str, Enum):
    VERIFIED = "verified"
    RESEARCH_FINDING = "research_finding"
    INTERPRETATION = "interpretation"
    HYPOTHESIS = "hypothesis"
    UNVERIFIED = "unverified"


class VerificationStatus(str, Enum):
    VERIFIED_PRIMARY = "verified_primary"
    VERIFIED_SECONDARY = "verified_secondary"
    NEEDS_REVIEW = "needs_review"
    REJECTED = "rejected"


class SourceType(str, Enum):
    PAPER = "paper"
    REPO = "repo"
    DOCS = "docs"
    SPEC = "spec"
    ARTICLE = "article"
    ISSUE = "issue"


class RelationshipType(str, Enum):
    SHARES_CONSTRAINT = "shares_constraint"
    ENABLES = "enables"
    CONTRASTS_APPROACH = "contrasts_approach"
    FEEDS_INTO = "feeds_into"


class ScopeLevel(str, Enum):
    WEEKEND = "weekend"
    TARGETED = "targeted"
    DEEP_RESEARCH = "deep_research"


class ProblemStatus(str, Enum):
    OPEN = "open"
    ACTIVE_EXPLORATION = "active_exploration"
    PARTIALLY_ADDRESSED = "partially_addressed"


class InvestigationStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    CHANGES_REQUESTED = "changes_requested"
    REJECTED = "rejected"


class QuestStatus(str, Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class ReportStatus(str, Enum):
    OPEN = "open"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


# ── Identity, Auth & Profiles ────────────────────────────────────────────────

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True)
    email: str = Field(unique=True, index=True)
    hashed_password: str
    # Legacy v0.1.0 columns kept intact for non-destructive backward compat
    API_key: Optional[str] = Field(default=None)
    API_provider: Optional[str] = Field(default=None)
    # v0.3.0 identity & RBAC fields (added additively on existing SQLite DBs)
    role: str = Field(default=UserRole.MEMBER.value, index=True)
    is_active: bool = Field(default=True, index=True)
    is_suspended: bool = Field(default=False, index=True)
    email_verified: bool = Field(default=False, index=True)
    created_at: Optional[datetime] = Field(default_factory=utcnow)
    last_login_at: Optional[datetime] = Field(default=None)

    trays: list["Tray"] = Relationship(back_populates="user")


class UserProfile(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", unique=True, index=True)
    display_name: str = Field(default="")
    bio: str = Field(default="")
    interests: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    expertise: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    links: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    preferred_scope: Optional[str] = Field(default=None)
    goal: str = Field(default="")
    onboarding_completed: bool = Field(default=False)
    streak_days: int = Field(default=0)
    last_contribution_date: Optional[str] = Field(default=None)
    updated_at: datetime = Field(default_factory=utcnow)


class UserSession(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    token_hash: str = Field(unique=True, index=True)
    user_agent: str = Field(default="")
    ip_address: str = Field(default="")
    created_at: datetime = Field(default_factory=utcnow)
    expires_at: datetime = Field(index=True)
    revoked_at: Optional[datetime] = Field(default=None, index=True)


class AuthToken(SQLModel, table=True):
    """Hashed one-time tokens for email verification and password reset."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    purpose: str = Field(index=True)  # "email_verify" | "password_reset"
    token_hash: str = Field(unique=True, index=True)
    expires_at: datetime
    used_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=utcnow)


class DevEmailOutbox(SQLModel, table=True):
    """Local-dev-only outbox storing verification/reset emails when SMTP isn't configured."""
    id: Optional[int] = Field(default=None, primary_key=True)
    recipient_email: str = Field(index=True)
    subject: str
    purpose: str
    preview_token: str
    action_url: str
    created_at: datetime = Field(default_factory=utcnow)


# ── Discovery Engine & Problem Atlas ─────────────────────────────────────────

class EngineeringProblem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    slug: str = Field(index=True, unique=True)
    title: str = Field(index=True)
    domain: str = Field(index=True)
    subdomains: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    statement: str
    background: str
    why_it_matters: str
    known_limitations: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    open_questions: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    epistemic_status: str = Field(default=EpistemicStatus.INTERPRETATION.value, index=True)
    scope_level: str = Field(default=ScopeLevel.TARGETED.value, index=True)
    status: str = Field(default=ProblemStatus.OPEN.value, index=True)
    is_featured: bool = Field(default=False, index=True)
    author_user_id: Optional[int] = Field(default=None, foreign_key="user.id", index=True)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

    approaches: list["ProblemApproach"] = Relationship(
        back_populates="problem",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )
    references: list["ResearchReference"] = Relationship(
        back_populates="problem",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )
    experiments: list["ExperimentPath"] = Relationship(
        back_populates="problem",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )
    signals: list["FeedItem"] = Relationship(back_populates="problem")


class ProblemApproach(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    problem_id: int = Field(foreign_key="engineeringproblem.id", index=True)
    name: str
    summary: str
    maturity: str = Field(default="active")
    strengths: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    limitations: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    source_url: Optional[str] = Field(default=None)

    problem: Optional[EngineeringProblem] = Relationship(back_populates="approaches")


class ResearchReference(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    problem_id: int = Field(foreign_key="engineeringproblem.id", index=True)
    submitted_by_user_id: Optional[int] = Field(default=None, foreign_key="user.id", index=True)
    title: str
    source_type: str = Field(default=SourceType.DOCS.value, index=True)
    authors_or_org: str
    year: Optional[int] = Field(default=None)
    identifier: Optional[str] = Field(default=None)
    url: str
    verification_status: str = Field(default=VerificationStatus.NEEDS_REVIEW.value, index=True)
    epistemic_status: str = Field(default=EpistemicStatus.UNVERIFIED.value, index=True)
    note: str = Field(default="")

    problem: Optional[EngineeringProblem] = Relationship(back_populates="references")


class ExperimentPath(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    problem_id: int = Field(foreign_key="engineeringproblem.id", index=True)
    title: str
    objective: str
    effort_estimate: str
    hardware_requirements: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    software_requirements: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    methodology: str
    success_metric: str
    risk_or_failure_mode: str = Field(default="")

    problem: Optional[EngineeringProblem] = Relationship(back_populates="experiments")


class FeedItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    problem_id: Optional[int] = Field(default=None, foreign_key="engineeringproblem.id", index=True)
    author_user_id: Optional[int] = Field(default=None, foreign_key="user.id", index=True)
    title: str = Field(index=True)
    card_type: str = Field(index=True)
    domain: str = Field(default="General", index=True)
    source_url: str = Field(index=True)
    content_snippet: str
    highlight_terms: Optional[list[str]] = Field(default=None, sa_column=Column(JSON))
    epistemic_status: str = Field(default=EpistemicStatus.INTERPRETATION.value, index=True)
    effort_tag: Optional[str] = Field(default=None)
    created_at: Optional[datetime] = Field(default_factory=utcnow)

    problem: Optional[EngineeringProblem] = Relationship(back_populates="signals")


class ProblemConnection(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    source_problem_id: int = Field(foreign_key="engineeringproblem.id", index=True)
    target_problem_id: int = Field(foreign_key="engineeringproblem.id", index=True)
    relationship_type: str = Field(default=RelationshipType.SHARES_CONSTRAINT.value, index=True)
    rationale: str
    shared_concept: str


class DossierVisual(SQLModel, table=True):
    """Structured `grip_graphics` visual specification attached to a dossier."""
    id: Optional[int] = Field(default=None, primary_key=True)
    problem_id: int = Field(foreign_key="engineeringproblem.id", index=True)
    placement: str = Field(default="how_it_works")  # overview | how_it_works | technical_insight
    spec_json: dict = Field(default_factory=dict, sa_column=Column(JSON, nullable=False))
    order_index: int = Field(default=0)
    created_at: datetime = Field(default_factory=utcnow)


# ── Investigations & Peer Reviews ────────────────────────────────────────────

class Investigation(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    slug: str = Field(index=True, unique=True)
    author_user_id: int = Field(foreign_key="user.id", index=True)
    problem_id: Optional[int] = Field(default=None, foreign_key="engineeringproblem.id", index=True)
    title: str = Field(index=True)
    domain: str = Field(index=True)
    objective: str
    hypothesis: str = Field(default="")
    methodology: str
    tools_components: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    implementation: str = Field(default="")
    results: str = Field(default="")
    failures: str = Field(default="")
    observations: str = Field(default="")
    references: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    conclusions: str = Field(default="")
    future_possibilities: str = Field(default="")
    status: str = Field(default=InvestigationStatus.DRAFT.value, index=True)
    review_note: str = Field(default="")
    reviewed_by_user_id: Optional[int] = Field(default=None, foreign_key="user.id")
    reviewed_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class ContributionReview(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    investigation_id: int = Field(foreign_key="investigation.id", index=True)
    reviewer_user_id: int = Field(foreign_key="user.id", index=True)
    decision: str  # "approve" | "request_changes" | "reject" | "comment"
    technical_accuracy: int = Field(default=3, ge=1, le=5)
    reproducibility: int = Field(default=3, ge=1, le=5)
    comment: str = Field(default="")
    created_at: datetime = Field(default_factory=utcnow)


# ── Trays (Saved Discoveries & Notes) ────────────────────────────────────────

class Tray(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    description: Optional[str] = Field(default="")
    user_id: Optional[int] = Field(default=None, foreign_key="user.id", index=True)
    created_at: Optional[datetime] = Field(default_factory=utcnow)

    user: Optional[User] = Relationship(back_populates="trays")
    items: list["TrayItem"] = Relationship(
        back_populates="tray",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )


class TrayItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    tray_id: int = Field(foreign_key="tray.id", index=True)
    problem_id: int = Field(foreign_key="engineeringproblem.id", index=True)
    note: str = Field(default="")
    added_at: datetime = Field(default_factory=utcnow)

    tray: Optional[Tray] = Relationship(back_populates="items")


# ── Gamification, Ledgers, Quests & Rewards ──────────────────────────────────

class XPTransaction(SQLModel, table=True):
    """Immutable XP ledger. Corrections use compensating negative rows."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    amount: int
    source_action: str = Field(index=True)
    reason: str
    domain: str = Field(default="General", index=True)
    idempotency_key: str = Field(unique=True, index=True)
    actor_user_id: Optional[int] = Field(default=None, foreign_key="user.id")
    created_at: datetime = Field(default_factory=utcnow)


class GPTransaction(SQLModel, table=True):
    """Immutable Grip Points (GP) ledger. Redemptions record negative amounts."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    amount: int
    source_action: str = Field(index=True)
    reason: str
    idempotency_key: str = Field(unique=True, index=True)
    actor_user_id: Optional[int] = Field(default=None, foreign_key="user.id")
    created_at: datetime = Field(default_factory=utcnow)


class Achievement(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(unique=True, index=True)
    title: str
    description: str
    category: str = Field(default="contribution")
    criteria_type: str  # "approved_investigations" | "verified_refs" | "xp_total" | "reviews" | "quests_done"
    criteria_threshold: int
    xp_bonus: int = Field(default=0)
    gp_bonus: int = Field(default=0)


class UserAchievement(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("user_id", "achievement_id"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    achievement_id: int = Field(foreign_key="achievement.id", index=True)
    unlocked_at: datetime = Field(default_factory=utcnow)


class Quest(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    slug: str = Field(unique=True, index=True)
    title: str
    description: str
    domain: str = Field(index=True)
    difficulty: str = Field(default="intermediate")  # beginner | intermediate | advanced
    requirements: str
    verification_condition: str
    xp_reward: int = Field(default=100)
    gp_reward: int = Field(default=40)
    is_seasonal: bool = Field(default=False)
    deadline_label: Optional[str] = Field(default=None)
    status: str = Field(default=QuestStatus.ACTIVE.value, index=True)
    created_at: datetime = Field(default_factory=utcnow)


class QuestProgress(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("quest_id", "user_id"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    quest_id: int = Field(foreign_key="quest.id", index=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    evidence_url: str = Field(default="")
    notes: str = Field(default="")
    status: str = Field(default="in_progress", index=True)  # in_progress | submitted | approved | rejected
    reviewed_by_user_id: Optional[int] = Field(default=None, foreign_key="user.id")
    updated_at: datetime = Field(default_factory=utcnow)


class RewardItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    slug: str = Field(unique=True, index=True)
    title: str
    description: str
    category: str  # feature | cosmetic | resource | badge | event
    gp_cost: int = Field(ge=1)
    stock: Optional[int] = Field(default=None)  # None = unlimited digital reward
    is_active: bool = Field(default=True, index=True)
    created_at: datetime = Field(default_factory=utcnow)


class Redemption(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    reward_id: int = Field(foreign_key="rewarditem.id", index=True)
    gp_spent: int
    status: str = Field(default="fulfilled")  # fulfilled | reversed
    idempotency_key: str = Field(unique=True, index=True)
    gp_transaction_id: Optional[int] = Field(default=None, foreign_key="gptransaction.id")
    created_at: datetime = Field(default_factory=utcnow)


# ── BYOK AI Credentials & Usage ──────────────────────────────────────────────

class ProviderCredential(SQLModel, table=True):
    """Stores ONLY encrypted API keys; plaintext is never persisted or returned."""
    __table_args__ = (UniqueConstraint("user_id", "provider"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    provider: str = Field(index=True)  # openai | anthropic | gemini | openrouter
    encrypted_api_key: str
    key_mask: str
    preferred_model: str
    status: str = Field(default="saved")  # saved | verified | invalid
    last_validated_at: Optional[datetime] = Field(default=None)
    last_error: str = Field(default="")
    updated_at: datetime = Field(default_factory=utcnow)


class AIUsageRecord(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    provider: str = Field(index=True)
    model: str
    task_type: str  # explain | gap_analysis | plan_experiment | summarize
    prompt_chars: int = Field(default=0)
    response_chars: int = Field(default=0)
    input_tokens: Optional[int] = Field(default=None)
    output_tokens: Optional[int] = Field(default=None)
    estimated_cost_usd: Optional[float] = Field(default=None)
    latency_ms: int = Field(default=0)
    status: str = Field(default="ok")  # ok | error
    error_message: str = Field(default="")
    created_at: datetime = Field(default_factory=utcnow)


# ── Reports & Audit Logs ─────────────────────────────────────────────────────

class Report(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    reporter_user_id: int = Field(foreign_key="user.id", index=True)
    target_type: str  # problem | investigation | reference | signal | user
    target_id: str
    reason: str
    details: str = Field(default="")
    status: str = Field(default=ReportStatus.OPEN.value, index=True)
    resolution_note: str = Field(default="")
    resolved_by_user_id: Optional[int] = Field(default=None, foreign_key="user.id")
    created_at: datetime = Field(default_factory=utcnow)
    resolved_at: Optional[datetime] = Field(default=None)


class AuditLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    actor_user_id: Optional[int] = Field(default=None, foreign_key="user.id", index=True)
    action: str = Field(index=True)
    target_type: str
    target_id: str
    summary: str
    details: dict = Field(default_factory=dict, sa_column=Column(JSON, nullable=False))
    created_at: datetime = Field(default_factory=utcnow)
