"""Structured engineering investigations and peer review workflows."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

import config
from database import get_session
from models import (
    ContributionReview,
    EngineeringProblem,
    Investigation,
    InvestigationStatus,
    User,
    utcnow,
)
from routers.common import investigation_to_dict, unique_inv_slug
from schemas import InvestigationCreate, ReviewCreate
from security import has_permission
from services.auth_service import get_current_user_optional, record_audit, require_permission, require_user
from services.rewards_service import grant_action_reward

router = APIRouter(tags=["investigations"])


@router.get("/api/investigations")
def list_investigations(
    domain: Optional[str] = Query(default=None),
    problem_slug: Optional[str] = Query(default=None),
    mine: bool = Query(default=False),
    user: Optional[User] = Depends(get_current_user_optional),
    session: Session = Depends(get_session),
):
    rows = session.exec(select(Investigation)).all()
    by_user = {u.id: u for u in session.exec(select(User)).all()}
    by_prob = {p.id: p for p in session.exec(select(EngineeringProblem)).all()}

    visible = []
    for inv in rows:
        is_owner = user is not None and inv.author_user_id == user.id
        is_mod = user is not None and has_permission(user.role, "moderate:queue")
        if mine:
            if not is_owner:
                continue
        elif inv.status != InvestigationStatus.APPROVED.value and not (is_owner or is_mod):
            continue
        if domain and inv.domain.lower() != domain.lower():
            continue
        if problem_slug:
            prob = by_prob.get(inv.problem_id) if inv.problem_id else None
            if not prob or prob.slug != problem_slug:
                continue
        visible.append(investigation_to_dict(inv, by_user, by_prob))
    visible.sort(key=lambda x: x["created_at"] or "", reverse=True)
    return visible


@router.post("/api/investigations", status_code=201)
def create_investigation(
    payload: InvestigationCreate,
    user: User = Depends(require_permission("write:investigation")),
    session: Session = Depends(get_session),
):
    problem_id = None
    if payload.problem_slug:
        prob = session.exec(select(EngineeringProblem).where(EngineeringProblem.slug == payload.problem_slug)).first()
        if not prob:
            raise HTTPException(status_code=404, detail="Linked problem not found.")
        problem_id = prob.id
    inv = Investigation(
        slug=unique_inv_slug(session, payload.title),
        author_user_id=user.id,
        problem_id=problem_id,
        title=payload.title.strip(),
        domain=payload.domain.strip(),
        objective=payload.objective.strip(),
        hypothesis=payload.hypothesis.strip(),
        methodology=payload.methodology.strip(),
        tools_components=[x.strip() for x in payload.tools_components if x.strip()],
        implementation=payload.implementation.strip(),
        results=payload.results.strip(),
        failures=payload.failures.strip(),
        observations=payload.observations.strip(),
        references=[x.strip() for x in payload.references if x.strip()],
        conclusions=payload.conclusions.strip(),
        future_possibilities=payload.future_possibilities.strip(),
        status=InvestigationStatus.SUBMITTED.value if payload.submit_for_review else InvestigationStatus.DRAFT.value,
    )
    session.add(inv)
    session.commit()
    session.refresh(inv)
    by_user = {user.id: user}
    by_prob = {p.id: p for p in session.exec(select(EngineeringProblem)).all()}
    return investigation_to_dict(inv, by_user, by_prob)


@router.get("/api/investigations/{slug}")
def get_investigation(
    slug: str,
    user: Optional[User] = Depends(get_current_user_optional),
    session: Session = Depends(get_session),
):
    inv = session.exec(select(Investigation).where(Investigation.slug == slug)).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found.")
    is_owner = user is not None and inv.author_user_id == user.id
    is_mod = user is not None and has_permission(user.role, "moderate:queue")
    if inv.status != InvestigationStatus.APPROVED.value and not (is_owner or is_mod):
        raise HTTPException(status_code=403, detail="This investigation is not publicly approved yet.")
    by_user = {u.id: u for u in session.exec(select(User)).all()}
    by_prob = {p.id: p for p in session.exec(select(EngineeringProblem)).all()}
    reviews = session.exec(select(ContributionReview).where(ContributionReview.investigation_id == inv.id)).all()
    data = investigation_to_dict(inv, by_user, by_prob)
    data["reviews"] = [
        {
            "id": r.id,
            "reviewer_username": by_user[r.reviewer_user_id].username if r.reviewer_user_id in by_user else "unknown",
            "decision": r.decision,
            "technical_accuracy": r.technical_accuracy,
            "reproducibility": r.reproducibility,
            "comment": r.comment,
            "created_at": r.created_at.isoformat(),
        }
        for r in reviews
    ]
    return data


@router.post("/api/investigations/{slug}/submit")
def submit_investigation(slug: str, user: User = Depends(require_user), session: Session = Depends(get_session)):
    inv = session.exec(select(Investigation).where(Investigation.slug == slug)).first()
    if not inv or inv.author_user_id != user.id:
        raise HTTPException(status_code=404, detail="Investigation not found or not owned by you.")
    if inv.status == InvestigationStatus.APPROVED.value:
        raise HTTPException(status_code=409, detail="Investigation is already approved.")
    inv.status = InvestigationStatus.SUBMITTED.value
    inv.updated_at = utcnow()
    session.add(inv)
    session.commit()
    return {"status": inv.status}


@router.post("/api/investigations/{slug}/reviews", status_code=201)
def review_investigation(
    slug: str,
    payload: ReviewCreate,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    inv = session.exec(select(Investigation).where(Investigation.slug == slug)).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found.")
    if inv.author_user_id == user.id:
        raise HTTPException(status_code=400, detail="You cannot review your own investigation.")

    rev = ContributionReview(
        investigation_id=inv.id,
        reviewer_user_id=user.id,
        decision=payload.decision,
        technical_accuracy=payload.technical_accuracy,
        reproducibility=payload.reproducibility,
        comment=payload.comment.strip(),
    )
    session.add(rev)
    session.flush()

    reward_info = None
    if has_permission(user.role, "moderate:queue") and payload.decision in ("approve", "reject", "request_changes"):
        inv.status = {
            "approve": InvestigationStatus.APPROVED.value,
            "reject": InvestigationStatus.REJECTED.value,
            "request_changes": InvestigationStatus.CHANGES_REQUESTED.value,
        }[payload.decision]
        inv.review_note = payload.comment.strip()
        inv.reviewed_by_user_id = user.id
        inv.reviewed_at = utcnow()
        session.add(inv)
        record_audit(session, user.id, f"investigation.{payload.decision}", "investigation", str(inv.id), f"Moderator {payload.decision}d '{inv.title}'")

        if payload.decision == "approve":
            rule = config.REWARD_RULES["investigation_approved"]
            reward_info = grant_action_reward(
                session,
                user_id=inv.author_user_id,
                action="investigation_approved",
                xp=rule["xp"],
                gp=rule["gp"],
                reason=f"Approved investigation: {inv.title}",
                idempotency_key=f"inv-approve:{inv.id}",
                domain=inv.domain,
                actor_user_id=user.id,
            )

    rr = config.REWARD_RULES["peer_review_submitted"]
    reviewer_reward = grant_action_reward(
        session,
        user_id=user.id,
        action="peer_review_submitted",
        xp=rr["xp"],
        gp=rr["gp"],
        reason=f"Peer review on: {inv.title}",
        idempotency_key=f"review:{inv.id}:{user.id}",
        domain=inv.domain,
        actor_user_id=user.id,
    )
    session.commit()
    return {
        "review_id": rev.id,
        "investigation_status": inv.status,
        "author_reward": reward_info,
        "reviewer_reward": reviewer_reward,
    }
