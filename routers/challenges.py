"""Challenges: quests, immutable XP/GP ledger overview, rewards marketplace, and leaderboard."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from database import get_session
from models import (
    Achievement,
    GPTransaction,
    Quest,
    QuestProgress,
    QuestStatus,
    Redemption,
    RewardItem,
    User,
    UserAchievement,
    XPTransaction,
    utcnow,
)
from schemas import QuestSubmitRequest, RedeemRequest
from services.auth_service import get_current_user_optional, require_permission, require_user
from services.rewards_service import (
    build_leaderboard,
    compute_level,
    get_gp_balance,
    get_xp_balance,
    redeem_reward_atomic,
)

router = APIRouter(tags=["challenges"])


@router.get("/api/rewards/overview")
def rewards_overview(user: Optional[User] = Depends(get_current_user_optional), session: Session = Depends(get_session)):
    achievements = session.exec(select(Achievement)).all()
    if not user:
        return {
            "authenticated": False,
            "level": compute_level(0),
            "gp_balance": 0,
            "xp_history": [],
            "gp_history": [],
            "achievements": [{"code": a.code, "title": a.title, "description": a.description, "xp_bonus": a.xp_bonus, "gp_bonus": a.gp_bonus, "unlocked": False} for a in achievements],
            "redemptions": [],
        }

    xp = get_xp_balance(session, user.id)
    gp = get_gp_balance(session, user.id)
    unlocked_ids = {ua.achievement_id for ua in session.exec(select(UserAchievement).where(UserAchievement.user_id == user.id)).all()}
    xp_rows = sorted(session.exec(select(XPTransaction).where(XPTransaction.user_id == user.id)).all(), key=lambda x: x.id or 0, reverse=True)
    gp_rows = sorted(session.exec(select(GPTransaction).where(GPTransaction.user_id == user.id)).all(), key=lambda x: x.id or 0, reverse=True)
    rewards_by_id = {r.id: r for r in session.exec(select(RewardItem)).all()}
    redemptions = session.exec(select(Redemption).where(Redemption.user_id == user.id)).all()

    return {
        "authenticated": True,
        "level": compute_level(xp),
        "gp_balance": gp,
        "xp_history": [{"id": x.id, "amount": x.amount, "action": x.source_action, "reason": x.reason, "domain": x.domain, "created_at": x.created_at.isoformat()} for x in xp_rows[:30]],
        "gp_history": [{"id": g.id, "amount": g.amount, "action": g.source_action, "reason": g.reason, "created_at": g.created_at.isoformat()} for g in gp_rows[:30]],
        "achievements": [{"code": a.code, "title": a.title, "description": a.description, "xp_bonus": a.xp_bonus, "gp_bonus": a.gp_bonus, "unlocked": a.id in unlocked_ids} for a in achievements],
        "redemptions": [{"id": rd.id, "reward_title": rewards_by_id[rd.reward_id].title if rd.reward_id in rewards_by_id else "Reward", "gp_spent": rd.gp_spent, "status": rd.status, "created_at": rd.created_at.isoformat()} for rd in redemptions],
    }


@router.get("/api/quests")
def list_quests(user: Optional[User] = Depends(get_current_user_optional), session: Session = Depends(get_session)):
    quests = session.exec(select(Quest).where(Quest.status == QuestStatus.ACTIVE.value)).all()
    progress_by_quest = {}
    if user:
        for qp in session.exec(select(QuestProgress).where(QuestProgress.user_id == user.id)).all():
            progress_by_quest[qp.quest_id] = qp
    return [
        {
            "id": q.id,
            "slug": q.slug,
            "title": q.title,
            "description": q.description,
            "domain": q.domain,
            "difficulty": q.difficulty,
            "requirements": q.requirements,
            "verification_condition": q.verification_condition,
            "xp_reward": q.xp_reward,
            "gp_reward": q.gp_reward,
            "is_seasonal": q.is_seasonal,
            "deadline_label": q.deadline_label,
            "my_status": progress_by_quest[q.id].status if q.id in progress_by_quest else None,
        }
        for q in quests
    ]


@router.post("/api/quests/{slug}/submit")
def submit_quest(slug: str, payload: QuestSubmitRequest, user: User = Depends(require_user), session: Session = Depends(get_session)):
    q = session.exec(select(Quest).where(Quest.slug == slug)).first()
    if not q or q.status != QuestStatus.ACTIVE.value:
        raise HTTPException(status_code=404, detail="Quest not found or inactive.")
    qp = session.exec(select(QuestProgress).where(QuestProgress.quest_id == q.id, QuestProgress.user_id == user.id)).first()
    if qp and qp.status == "approved":
        raise HTTPException(status_code=409, detail="You already completed this quest.")
    if qp:
        qp.evidence_url = payload.evidence_url
        qp.notes = payload.notes.strip()
        qp.status = "submitted"
        qp.updated_at = utcnow()
    else:
        qp = QuestProgress(quest_id=q.id, user_id=user.id, evidence_url=payload.evidence_url, notes=payload.notes.strip(), status="submitted")
    session.add(qp)
    session.commit()
    return {"status": "submitted", "quest_slug": slug}


@router.get("/api/rewards/catalog")
def list_rewards_catalog(session: Session = Depends(get_session)):
    rows = session.exec(select(RewardItem).where(RewardItem.is_active == True)).all()  # noqa: E712
    return [
        {"id": r.id, "slug": r.slug, "title": r.title, "description": r.description, "category": r.category, "gp_cost": r.gp_cost, "stock": r.stock}
        for r in rows
    ]


@router.post("/api/rewards/{slug}/redeem")
def redeem_reward(slug: str, payload: RedeemRequest, user: User = Depends(require_permission("redeem:reward")), session: Session = Depends(get_session)):
    redemption = redeem_reward_atomic(session, user.id, slug, f"{user.id}:{payload.idempotency_key}")
    return {
        "redemption_id": redemption.id,
        "gp_spent": redemption.gp_spent,
        "status": redemption.status,
        "gp_balance": get_gp_balance(session, user.id),
    }


@router.get("/api/leaderboard")
def leaderboard(domain: Optional[str] = Query(default=None), session: Session = Depends(get_session)):
    return build_leaderboard(session, domain=domain, limit=25)
