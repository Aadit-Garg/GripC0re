"""
Server-authoritative gamification & reward economy engine.
All XP/GP balances are derived directly from immutable transaction ledgers.
Duplicate grants are prevented via unique idempotency keys.
Redemptions validate balance & stock atomically inside the DB transaction.
"""

from datetime import date
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from models import (
    Achievement,
    ContributionReview,
    GPTransaction,
    Investigation,
    InvestigationStatus,
    QuestProgress,
    Redemption,
    ResearchReference,
    RewardItem,
    User,
    UserAchievement,
    UserProfile,
    VerificationStatus,
    XPTransaction,
    utcnow,
)

# Level thresholds: cumulative XP needed for each level
LEVEL_CURVE = [
    (1, 0, "Observer"),
    (2, 100, "Apprentice"),
    (3, 250, "Tinkerer"),
    (4, 500, "Investigator"),
    (5, 850, "Researcher"),
    (6, 1300, "Systems Builder"),
    (7, 1900, "Principal Fellow"),
    (8, 2700, "Atlas Architect"),
]


def compute_level(xp_total: int) -> dict:
    current = LEVEL_CURVE[0]
    next_level = LEVEL_CURVE[1]
    for idx, entry in enumerate(LEVEL_CURVE):
        if xp_total >= entry[1]:
            current = entry
            next_level = LEVEL_CURVE[idx + 1] if idx + 1 < len(LEVEL_CURVE) else None
    if next_level:
        span = max(next_level[1] - current[1], 1)
        progress_pct = min(100, int(((xp_total - current[1]) / span) * 100))
        next_xp = next_level[1]
    else:
        progress_pct = 100
        next_xp = None
    return {
        "level": current[0],
        "title": current[2],
        "xp_total": xp_total,
        "level_floor_xp": current[1],
        "next_level_xp": next_xp,
        "progress_pct": progress_pct,
    }


def get_xp_balance(session: Session, user_id: int) -> int:
    rows = session.exec(select(XPTransaction.amount).where(XPTransaction.user_id == user_id)).all()
    return int(sum(rows))


def get_gp_balance(session: Session, user_id: int) -> int:
    rows = session.exec(select(GPTransaction.amount).where(GPTransaction.user_id == user_id)).all()
    return int(sum(rows))


def award_xp(
    session: Session,
    user_id: int,
    amount: int,
    source_action: str,
    reason: str,
    idempotency_key: str,
    domain: str = "General",
    actor_user_id: Optional[int] = None,
) -> Optional[XPTransaction]:
    existing = session.exec(
        select(XPTransaction).where(XPTransaction.idempotency_key == idempotency_key)
    ).first()
    if existing:
        return None
    tx = XPTransaction(
        user_id=user_id,
        amount=amount,
        source_action=source_action,
        reason=reason,
        domain=domain,
        idempotency_key=idempotency_key,
        actor_user_id=actor_user_id,
    )
    session.add(tx)
    session.flush()
    return tx


def award_gp(
    session: Session,
    user_id: int,
    amount: int,
    source_action: str,
    reason: str,
    idempotency_key: str,
    actor_user_id: Optional[int] = None,
) -> Optional[GPTransaction]:
    existing = session.exec(
        select(GPTransaction).where(GPTransaction.idempotency_key == idempotency_key)
    ).first()
    if existing:
        return None
    tx = GPTransaction(
        user_id=user_id,
        amount=amount,
        source_action=source_action,
        reason=reason,
        idempotency_key=idempotency_key,
        actor_user_id=actor_user_id,
    )
    session.add(tx)
    session.flush()
    return tx


def update_streak(session: Session, user_id: int) -> None:
    profile = session.exec(select(UserProfile).where(UserProfile.user_id == user_id)).first()
    if not profile:
        return
    today_iso = date.today().isoformat()
    if profile.last_contribution_date == today_iso:
        return
    if profile.last_contribution_date:
        prev = date.fromisoformat(profile.last_contribution_date)
        delta = (date.today() - prev).days
        profile.streak_days = profile.streak_days + 1 if delta == 1 else 1
    else:
        profile.streak_days = 1
    profile.last_contribution_date = today_iso
    profile.updated_at = utcnow()
    session.add(profile)


def evaluate_achievements(session: Session, user_id: int) -> list[dict]:
    """Check & unlock any newly earned achievements for a user. Returns unlocked list."""
    achievements = session.exec(select(Achievement)).all()
    already = {
        ua.achievement_id
        for ua in session.exec(select(UserAchievement).where(UserAchievement.user_id == user_id)).all()
    }

    xp_total = get_xp_balance(session, user_id)
    approved_inv = len(
        session.exec(
            select(Investigation.id).where(
                Investigation.author_user_id == user_id,
                Investigation.status == InvestigationStatus.APPROVED.value,
            )
        ).all()
    )
    verified_refs = len(
        session.exec(
            select(ResearchReference.id).where(
                ResearchReference.submitted_by_user_id == user_id,
                ResearchReference.verification_status == VerificationStatus.VERIFIED_PRIMARY.value,
            )
        ).all()
    )
    reviews_done = len(
        session.exec(
            select(ContributionReview.id).where(ContributionReview.reviewer_user_id == user_id)
        ).all()
    )
    quests_done = len(
        session.exec(
            select(QuestProgress.id).where(
                QuestProgress.user_id == user_id,
                QuestProgress.status == "approved",
            )
        ).all()
    )

    metrics = {
        "xp_total": xp_total,
        "approved_investigations": approved_inv,
        "verified_refs": verified_refs,
        "reviews": reviews_done,
        "quests_done": quests_done,
    }

    unlocked: list[dict] = []
    for ach in achievements:
        if ach.id in already:
            continue
        if metrics.get(ach.criteria_type, 0) >= ach.criteria_threshold:
            session.add(UserAchievement(user_id=user_id, achievement_id=ach.id))
            session.flush()
            if ach.xp_bonus > 0:
                award_xp(
                    session,
                    user_id=user_id,
                    amount=ach.xp_bonus,
                    source_action="achievement_bonus",
                    reason=f"Unlocked achievement: {ach.title}",
                    idempotency_key=f"ach-xp:{user_id}:{ach.code}",
                )
            if ach.gp_bonus > 0:
                award_gp(
                    session,
                    user_id=user_id,
                    amount=ach.gp_bonus,
                    source_action="achievement_bonus",
                    reason=f"Unlocked achievement: {ach.title}",
                    idempotency_key=f"ach-gp:{user_id}:{ach.code}",
                )
            unlocked.append({"code": ach.code, "title": ach.title, "xp_bonus": ach.xp_bonus, "gp_bonus": ach.gp_bonus})
    return unlocked


def grant_action_reward(
    session: Session,
    user_id: int,
    action: str,
    xp: int,
    gp: int,
    reason: str,
    idempotency_key: str,
    domain: str = "General",
    actor_user_id: Optional[int] = None,
) -> dict:
    xp_tx = award_xp(session, user_id, xp, action, reason, f"xp:{idempotency_key}", domain=domain, actor_user_id=actor_user_id)
    gp_tx = award_gp(session, user_id, gp, action, reason, f"gp:{idempotency_key}", actor_user_id=actor_user_id)
    if xp_tx or gp_tx:
        update_streak(session, user_id)
    unlocked = evaluate_achievements(session, user_id)
    return {
        "xp_awarded": xp if xp_tx else 0,
        "gp_awarded": gp if gp_tx else 0,
        "duplicate": xp_tx is None and gp_tx is None,
        "unlocked_achievements": unlocked,
        "level": compute_level(get_xp_balance(session, user_id)),
        "gp_balance": get_gp_balance(session, user_id),
    }


def redeem_reward_atomic(
    session: Session,
    user_id: int,
    reward_slug: str,
    idempotency_key: str,
) -> Redemption:
    existing = session.exec(
        select(Redemption).where(Redemption.idempotency_key == idempotency_key)
    ).first()
    if existing:
        if existing.user_id != user_id:
            raise HTTPException(status_code=409, detail="Idempotency key already used.")
        return existing

    reward = session.exec(select(RewardItem).where(RewardItem.slug == reward_slug)).first()
    if not reward or not reward.is_active:
        raise HTTPException(status_code=404, detail="Reward not found or unavailable.")

    if reward.stock is not None and reward.stock <= 0:
        raise HTTPException(status_code=409, detail="Reward is out of stock.")

    balance = get_gp_balance(session, user_id)
    if balance < reward.gp_cost:
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient GP balance ({balance} GP available, {reward.gp_cost} GP required).",
        )

    gp_tx = GPTransaction(
        user_id=user_id,
        amount=-reward.gp_cost,
        source_action="reward_redemption",
        reason=f"Redeemed reward: {reward.title}",
        idempotency_key=f"redeem-gp:{idempotency_key}",
        actor_user_id=user_id,
    )
    session.add(gp_tx)
    session.flush()

    if reward.stock is not None:
        reward.stock -= 1
        session.add(reward)

    redemption = Redemption(
        user_id=user_id,
        reward_id=reward.id,
        gp_spent=reward.gp_cost,
        status="fulfilled",
        idempotency_key=idempotency_key,
        gp_transaction_id=gp_tx.id,
    )
    session.add(redemption)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="Duplicate redemption request.") from exc
    session.refresh(redemption)
    return redemption


def build_leaderboard(session: Session, domain: Optional[str] = None, limit: int = 20) -> list[dict]:
    users = {u.id: u for u in session.exec(select(User).where(User.is_suspended == False)).all()}  # noqa: E712
    stmt = select(XPTransaction)
    if domain:
        stmt = stmt.where(XPTransaction.domain == domain)
    totals: dict[int, int] = {}
    for tx in session.exec(stmt).all():
        if tx.user_id in users:
            totals[tx.user_id] = totals.get(tx.user_id, 0) + tx.amount

    ranked = sorted(totals.items(), key=lambda pair: pair[1], reverse=True)[:limit]
    out = []
    for rank, (uid, xp) in enumerate(ranked, start=1):
        u = users[uid]
        lvl = compute_level(get_xp_balance(session, uid))
        out.append({
            "rank": rank,
            "username": u.username,
            "role": u.role,
            "xp": xp,
            "level": lvl["level"],
            "level_title": lvl["title"],
        })
    return out
