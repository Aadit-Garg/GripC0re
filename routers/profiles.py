"""Public and editable user profile routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from database import get_session
from models import (
    Achievement,
    ContributionReview,
    Investigation,
    InvestigationStatus,
    ResearchReference,
    User,
    UserAchievement,
    VerificationStatus,
    utcnow,
)
from schemas import OnboardingRequest, ProfileUpdateRequest
from services.auth_service import ensure_profile, require_user
from services.rewards_service import compute_level, get_gp_balance, get_xp_balance

router = APIRouter(tags=["profiles"])


@router.post("/api/profiles/me/onboarding")
def complete_onboarding(payload: OnboardingRequest, user: User = Depends(require_user), session: Session = Depends(get_session)):
    profile = ensure_profile(session, user)
    if not payload.skipped:
        profile.interests = [x.strip() for x in payload.interests if x.strip()][:15]
        if payload.preferred_scope in ("targeted", "intermediate", "deep", "exploratory", "narrow", None, ""):
            profile.preferred_scope = payload.preferred_scope or None
        if payload.goal in ("read", "build", "document", ""):
            profile.goal = payload.goal
    profile.onboarding_completed = True
    profile.updated_at = utcnow()
    session.add(profile)
    session.commit()
    session.refresh(profile)
    return {
        "interests": list(profile.interests or []),
        "preferred_scope": profile.preferred_scope,
        "goal": profile.goal or "",
        "onboarding_completed": bool(profile.onboarding_completed),
    }


@router.patch("/api/profiles/me")
def update_my_profile(payload: ProfileUpdateRequest, user: User = Depends(require_user), session: Session = Depends(get_session)):
    profile = ensure_profile(session, user)
    if payload.display_name is not None:
        profile.display_name = payload.display_name.strip()
    if payload.bio is not None:
        profile.bio = payload.bio.strip()
    if payload.interests is not None:
        profile.interests = [x.strip() for x in payload.interests if x.strip()][:15]
    if payload.expertise is not None:
        profile.expertise = [x.strip() for x in payload.expertise if x.strip()][:15]
    if payload.links is not None:
        profile.links = [x.strip() for x in payload.links if x.strip().startswith(("http://", "https://"))][:5]
    if payload.preferred_scope is not None:
        profile.preferred_scope = payload.preferred_scope.strip() or None
    if payload.goal is not None:
        profile.goal = payload.goal.strip()
    profile.updated_at = utcnow()
    session.add(profile)
    session.commit()
    session.refresh(profile)
    return {
        "display_name": profile.display_name,
        "bio": profile.bio,
        "interests": profile.interests,
        "expertise": profile.expertise,
        "links": profile.links,
        "preferred_scope": profile.preferred_scope,
        "goal": profile.goal or "",
        "onboarding_completed": bool(profile.onboarding_completed),
        "streak_days": profile.streak_days,
    }


@router.get("/api/profiles/{username}")
def get_public_profile(username: str, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.username == username)).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=404, detail="Profile not found.")
    profile = ensure_profile(session, user)
    session.commit()

    xp = get_xp_balance(session, user.id)
    gp = get_gp_balance(session, user.id)
    invs = session.exec(
        select(Investigation).where(
            Investigation.author_user_id == user.id,
            Investigation.status == InvestigationStatus.APPROVED.value,
        )
    ).all()
    all_ach = {a.id: a for a in session.exec(select(Achievement)).all()}
    unlocked = [
        {"code": all_ach[ua.achievement_id].code, "title": all_ach[ua.achievement_id].title, "description": all_ach[ua.achievement_id].description, "unlocked_at": ua.unlocked_at.isoformat()}
        for ua in session.exec(select(UserAchievement).where(UserAchievement.user_id == user.id)).all()
        if ua.achievement_id in all_ach
    ]
    refs_verified = len(session.exec(select(ResearchReference).where(ResearchReference.submitted_by_user_id == user.id, ResearchReference.verification_status == VerificationStatus.VERIFIED_PRIMARY.value)).all())
    reviews_done = len(session.exec(select(ContributionReview).where(ContributionReview.reviewer_user_id == user.id)).all())

    return {
        "username": user.username,
        "role": user.role,
        "email_verified": user.email_verified,
        "joined_at": user.created_at.isoformat() if user.created_at else None,
        "display_name": profile.display_name or user.username,
        "bio": profile.bio,
        "interests": list(profile.interests or []),
        "expertise": list(profile.expertise or []),
        "links": list(profile.links or []),
        "streak_days": profile.streak_days,
        "level": compute_level(xp),
        "gp_balance": gp,
        "stats": {
            "approved_investigations": len(invs),
            "verified_references": refs_verified,
            "reviews_completed": reviews_done,
            "achievements_unlocked": len(unlocked),
        },
        "achievements": unlocked,
        "investigations": [
            {"slug": i.slug, "title": i.title, "domain": i.domain, "status": i.status, "created_at": i.created_at.isoformat()}
            for i in invs
        ],
    }
