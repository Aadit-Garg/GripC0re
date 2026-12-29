"""Authentication, sessions, health, metadata, and hardened legacy user routes."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlmodel import Session, select

import config
from database import get_session
from models import (
    CardType,
    DevEmailOutbox,
    EngineeringProblem,
    EpistemicStatus,
    FeedItem,
    Investigation,
    InvestigationStatus,
    ProblemConnection,
    ProviderCredential,
    Quest,
    ResearchReference,
    RewardItem,
    Tray,
    User,
    UserRole,
    UserSession,
    VerificationStatus,
    utcnow,
)
from routers.common import rate_limit, to_user_read
from schemas import (
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    UserCreate,
    UserRead,
    VerifyEmailRequest,
)
from security import has_permission, hash_password, verify_password
from services.auth_service import (
    clear_session_cookie,
    consume_auth_token,
    create_session_cookie,
    ensure_profile,
    get_current_session_row,
    get_current_user_optional,
    issue_auth_token,
    record_audit,
    require_permission,
    require_user,
    revoke_session_by_cookie,
)
from services.byok_service import PROVIDER_CATALOG
from services.rewards_service import compute_level, get_gp_balance, get_xp_balance

router = APIRouter(tags=["auth"])


@router.get("/api/health")
def health(session: Session = Depends(get_session)):
    return {
        "status": "ok",
        "version": config.APP_VERSION,
        "env": config.ENV,
        "counts": {
            "problems": len(session.exec(select(EngineeringProblem)).all()),
            "references": len(session.exec(select(ResearchReference)).all()),
            "signals": len(session.exec(select(FeedItem)).all()),
            "investigations": len(session.exec(select(Investigation)).all()),
            "quests": len(session.exec(select(Quest)).all()),
            "rewards": len(session.exec(select(RewardItem)).all()),
        },
    }


@router.get("/api/meta")
def get_meta(user: Optional[User] = Depends(get_current_user_optional), session: Session = Depends(get_session)):
    problems = session.exec(select(EngineeringProblem)).all()
    refs = session.exec(select(ResearchReference)).all()
    signals = session.exec(select(FeedItem)).all()
    connections = session.exec(select(ProblemConnection)).all()
    trays = session.exec(select(Tray)).all()
    invs = session.exec(select(Investigation).where(Investigation.status == InvestigationStatus.APPROVED.value)).all()

    return {
        "version": config.APP_VERSION,
        "counts": {
            "problems": len(problems),
            "references": len(refs),
            "verified_references": sum(1 for r in refs if r.verification_status == VerificationStatus.VERIFIED_PRIMARY.value),
            "signals": len(signals),
            "connections": len(connections),
            "trays": len([t for t in trays if user is None or t.user_id in (None, user.id)]),
            "investigations": len(invs),
        },
        "domains": sorted({p.domain for p in problems}),
        "card_types": [
            {"id": CardType.FRICTION.value, "label": "Fricti0n", "color": "#D94E3B"},
            {"id": CardType.BRIDGE.value, "label": "Bridge", "color": "#0D9488"},
            {"id": CardType.DEEP_DIVE.value, "label": "Deep Dive", "color": "#C4710E"},
            {"id": CardType.OPPORTUNITY.value, "label": "0pportunity", "color": "#7C3AED"},
        ],
        "epistemic_statuses": [
            {"id": EpistemicStatus.VERIFIED.value, "label": "Verified", "description": "Confirmed against primary docs, code, or spec."},
            {"id": EpistemicStatus.RESEARCH_FINDING.value, "label": "Research Finding", "description": "Reported in a published paper or preprint."},
            {"id": EpistemicStatus.INTERPRETATION.value, "label": "Synthesis", "description": "Engineering interpretation connecting verified facts."},
            {"id": EpistemicStatus.HYPOTHESIS.value, "label": "Hypothesis", "description": "Testable proposition pending empirical validation."},
            {"id": EpistemicStatus.UNVERIFIED.value, "label": "Unverified", "description": "Lead or submission awaiting independent verification."},
        ],
        "oauth_providers": {
            "google": bool(config.GOOGLE_CLIENT_ID and config.GOOGLE_CLIENT_SECRET),
            "github": bool(config.GITHUB_CLIENT_ID and config.GITHUB_CLIENT_SECRET),
        },
        "dev_email_outbox": config.DEV_EMAIL_OUTBOX,
        "byok_providers": PROVIDER_CATALOG,
    }


@router.post("/api/auth/register", status_code=201)
def register(payload: RegisterRequest, request: Request, response: Response, session: Session = Depends(get_session)):
    ip = request.client.host if request.client else "local"
    rate_limit(f"auth-reg:{ip}", config.AUTH_RATE_LIMIT_MAX, config.AUTH_RATE_LIMIT_WINDOW_S)

    email = payload.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=422, detail="Please enter a valid email address.")
    if session.exec(select(User).where(User.username == payload.username)).first():
        raise HTTPException(status_code=409, detail="Username is already taken.")
    if session.exec(select(User).where(User.email == email)).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user = User(
        username=payload.username.strip(),
        email=email,
        hashed_password=hash_password(payload.password),
        role=UserRole.MEMBER.value,
        email_verified=False,
        is_active=True,
        is_suspended=False,
        created_at=utcnow(),
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    ensure_profile(session, user)
    session.commit()

    verify_token = issue_auth_token(session, user, "email_verify", ttl_hours=48)
    create_session_cookie(session, user, request, response)
    record_audit(session, user.id, "user.register", "user", str(user.id), f"Registered @{user.username}")
    session.commit()

    out = {
        "user": to_user_read(user, session).model_dump(),
        "message": "Account created. Please verify your email address.",
    }
    if config.DEV_EMAIL_OUTBOX:
        out["dev_verify_token"] = verify_token
    return out


@router.post("/api/auth/login")
def login(payload: LoginRequest, request: Request, response: Response, session: Session = Depends(get_session)):
    ip = request.client.host if request.client else "local"
    rate_limit(f"auth-login:{ip}", config.AUTH_RATE_LIMIT_MAX, config.AUTH_RATE_LIMIT_WINDOW_S)

    ident = payload.email_or_username.strip().lower()
    user = session.exec(select(User).where(User.email == ident)).first()
    if not user:
        user = session.exec(select(User).where(User.username == payload.email_or_username.strip())).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials.")
    if user.is_suspended or not user.is_active:
        raise HTTPException(status_code=403, detail="This account is suspended or deactivated.")

    ensure_profile(session, user)
    create_session_cookie(session, user, request, response)
    return {"user": to_user_read(user, session).model_dump()}


@router.post("/api/auth/logout")
def logout(request: Request, response: Response, session: Session = Depends(get_session)):
    revoke_session_by_cookie(session, request)
    clear_session_cookie(response)
    return {"status": "logged_out"}


@router.get("/api/auth/me")
def auth_me(user: Optional[User] = Depends(get_current_user_optional), session: Session = Depends(get_session)):
    if not user:
        return {"authenticated": False, "user": None}
    profile = ensure_profile(session, user)
    session.commit()
    xp = get_xp_balance(session, user.id)
    gp = get_gp_balance(session, user.id)
    return {
        "authenticated": True,
        "user": to_user_read(user, session).model_dump(),
        "profile": {
            "display_name": profile.display_name,
            "bio": profile.bio,
            "interests": list(profile.interests or []),
            "expertise": list(profile.expertise or []),
            "links": list(profile.links or []),
            "preferred_scope": profile.preferred_scope,
            "goal": profile.goal or "",
            "onboarding_completed": bool(profile.onboarding_completed),
            "streak_days": profile.streak_days,
        },
        "level": compute_level(xp),
        "gp_balance": gp,
        "permissions": sorted(list({p for p in [
            "write:investigation", "write:review", "moderate:queue", "admin:users", "admin:audit", "admin:rewards", "admin:quests"
        ] if has_permission(user.role, p)})),
    }


@router.post("/api/auth/verify-email")
def verify_email(payload: VerifyEmailRequest, session: Session = Depends(get_session)):
    user = consume_auth_token(session, payload.token, "email_verify")
    user.email_verified = True
    session.add(user)
    record_audit(session, user.id, "user.email_verified", "user", str(user.id), f"Verified email for @{user.username}")
    session.commit()
    return {"status": "verified", "email_verified": True}


@router.post("/api/auth/resend-verification")
def resend_verification(user: User = Depends(require_user), session: Session = Depends(get_session)):
    if user.email_verified:
        return {"status": "already_verified"}
    tok = issue_auth_token(session, user, "email_verify", ttl_hours=48)
    res = {"status": "sent"}
    if config.DEV_EMAIL_OUTBOX:
        res["dev_verify_token"] = tok
    return res


@router.post("/api/auth/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, request: Request, session: Session = Depends(get_session)):
    ip = request.client.host if request.client else "local"
    rate_limit(f"auth-forgot:{ip}", config.AUTH_RATE_LIMIT_MAX, config.AUTH_RATE_LIMIT_WINDOW_S)

    email = payload.email.strip().lower()
    user = session.exec(select(User).where(User.email == email)).first()
    res = {"status": "if_account_exists_email_sent"}
    if user:
        tok = issue_auth_token(session, user, "password_reset", ttl_hours=2)
        if config.DEV_EMAIL_OUTBOX:
            res["dev_reset_token"] = tok
    return res


@router.post("/api/auth/reset-password")
def reset_password(payload: ResetPasswordRequest, session: Session = Depends(get_session)):
    user = consume_auth_token(session, payload.token, "password_reset")
    user.hashed_password = hash_password(payload.new_password)
    session.add(user)
    for sess in session.exec(select(UserSession).where(UserSession.user_id == user.id, UserSession.revoked_at == None)).all():  # noqa: E711
        sess.revoked_at = utcnow()
        session.add(sess)
    record_audit(session, user.id, "user.password_reset", "user", str(user.id), "Password reset; active sessions revoked")
    session.commit()
    return {"status": "password_updated"}


@router.get("/api/auth/sessions")
def list_sessions(
    user: User = Depends(require_user),
    current: Optional[UserSession] = Depends(get_current_session_row),
    session: Session = Depends(get_session),
):
    rows = session.exec(select(UserSession).where(UserSession.user_id == user.id)).all()
    rows.sort(key=lambda r: r.created_at, reverse=True)
    return [
        {
            "id": r.id,
            "user_agent": r.user_agent,
            "ip_address": r.ip_address,
            "created_at": r.created_at.isoformat(),
            "expires_at": r.expires_at.isoformat(),
            "revoked_at": r.revoked_at.isoformat() if r.revoked_at else None,
            "is_current": current is not None and r.id == current.id,
        }
        for r in rows[:20]
    ]


@router.delete("/api/auth/sessions/{session_id}")
def revoke_session(session_id: int, user: User = Depends(require_user), session: Session = Depends(get_session)):
    row = session.get(UserSession, session_id)
    if not row or row.user_id != user.id:
        raise HTTPException(status_code=404, detail="Session not found.")
    row.revoked_at = utcnow()
    session.add(row)
    session.commit()
    return {"status": "revoked"}


@router.get("/api/auth/dev-outbox")
def dev_outbox(session: Session = Depends(get_session)):
    if not config.DEV_EMAIL_OUTBOX:
        raise HTTPException(status_code=404, detail="Dev email outbox is disabled.")
    rows = session.exec(select(DevEmailOutbox)).all()
    rows.sort(key=lambda r: r.id or 0, reverse=True)
    return [
        {
            "id": r.id,
            "recipient_email": r.recipient_email,
            "subject": r.subject,
            "purpose": r.purpose,
            "preview_token": r.preview_token,
            "action_url": r.action_url,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows[:15]
    ]


@router.delete("/api/auth/account")
def delete_my_account(response: Response, user: User = Depends(require_user), session: Session = Depends(get_session)):
    for cred in session.exec(select(ProviderCredential).where(ProviderCredential.user_id == user.id)).all():
        session.delete(cred)
    for sess in session.exec(select(UserSession).where(UserSession.user_id == user.id)).all():
        sess.revoked_at = utcnow()
        session.add(sess)
    user.is_active = False
    user.is_suspended = True
    user.API_key = None
    user.email = f"deleted-{user.id}-{int(utcnow().timestamp())}@deleted.invalid"
    session.add(user)
    record_audit(session, user.id, "user.account_deleted", "user", str(user.id), "User deleted own account; credentials purged")
    session.commit()
    clear_session_cookie(response)
    return {"status": "account_deleted"}


# ── Hardened Legacy User Routes ──────────────────────────────────────────────

@router.get("/api/users", response_model=list[UserRead])
def get_users(user: User = Depends(require_permission("admin:users")), session: Session = Depends(get_session)):
    return [to_user_read(u, session) for u in session.exec(select(User)).all()]


@router.post("/api/users", response_model=UserRead, status_code=201)
def set_user(user_data: UserCreate, session: Session = Depends(get_session)):
    email = user_data.email.strip().lower()
    if session.exec(select(User).where(User.username == user_data.username)).first():
        raise HTTPException(status_code=409, detail="Username already exists")
    if session.exec(select(User).where(User.email == email)).first():
        raise HTTPException(status_code=409, detail="Email already exists")
    user = User(
        username=user_data.username.strip(),
        email=email,
        hashed_password=hash_password(user_data.password),
        role=UserRole.MEMBER.value,
        API_provider=user_data.API_provider,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    ensure_profile(session, user)
    session.commit()
    return to_user_read(user, session)


@router.get("/api/users/{user_id}", response_model=UserRead)
def get_user(user_id: int, current: User = Depends(require_user), session: Session = Depends(get_session)):
    if current.id != user_id and not has_permission(current.role, "admin:users"):
        raise HTTPException(status_code=403, detail="Cannot view another user's private account details.")
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return to_user_read(user, session)
