"""Reports, moderation queue, RBAC user administration, and append-only audit logs."""

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

import config
from database import get_session
from models import (
    AuditLog,
    EngineeringProblem,
    Investigation,
    InvestigationStatus,
    Quest,
    QuestProgress,
    QuestStatus,
    Report,
    ReportStatus,
    ResearchReference,
    RewardItem,
    User,
    VerificationStatus,
    utcnow,
)
from routers.common import investigation_to_dict, slugify, to_user_read
from schemas import (
    ModerationActionRequest,
    QuestCreateRequest,
    ReportCreateRequest,
    RewardCreateRequest,
    RoleUpdateRequest,
)
from services.auth_service import record_audit, require_permission
from services.rewards_service import grant_action_reward

router = APIRouter(tags=["admin"])


@router.post("/api/reports", status_code=201)
def create_report(payload: ReportCreateRequest, user: User = Depends(require_permission("write:report")), session: Session = Depends(get_session)):
    rep = Report(reporter_user_id=user.id, target_type=payload.target_type, target_id=payload.target_id, reason=payload.reason.strip(), details=payload.details.strip())
    session.add(rep)
    session.commit()
    return {"id": rep.id, "status": rep.status}


@router.get("/api/admin/queue")
def admin_queue(user: User = Depends(require_permission("moderate:queue")), session: Session = Depends(get_session)):
    by_user = {u.id: u for u in session.exec(select(User)).all()}
    by_prob = {p.id: p for p in session.exec(select(EngineeringProblem)).all()}
    quests_by_id = {q.id: q for q in session.exec(select(Quest)).all()}

    pending_invs = [investigation_to_dict(i, by_user, by_prob) for i in session.exec(select(Investigation).where(Investigation.status == InvestigationStatus.SUBMITTED.value)).all()]
    pending_refs = [
        {"id": r.id, "title": r.title, "url": r.url, "problem_slug": by_prob[r.problem_id].slug if r.problem_id in by_prob else None, "note": r.note}
        for r in session.exec(select(ResearchReference).where(ResearchReference.verification_status == VerificationStatus.NEEDS_REVIEW.value)).all()
    ]
    pending_quests = [
        {"id": qp.id, "quest_title": quests_by_id[qp.quest_id].title if qp.quest_id in quests_by_id else "Quest", "username": by_user[qp.user_id].username if qp.user_id in by_user else "unknown", "evidence_url": qp.evidence_url, "notes": qp.notes}
        for qp in session.exec(select(QuestProgress).where(QuestProgress.status == "submitted")).all()
    ]
    open_reports = [
        {"id": rp.id, "target_type": rp.target_type, "target_id": rp.target_id, "reason": rp.reason, "details": rp.details}
        for rp in session.exec(select(Report).where(Report.status == ReportStatus.OPEN.value)).all()
    ]
    return {"investigations": pending_invs, "references": pending_refs, "quest_submissions": pending_quests, "reports": open_reports}


@router.post("/api/admin/references/{ref_id}/verify")
def admin_verify_ref(ref_id: int, payload: ModerationActionRequest, user: User = Depends(require_permission("moderate:verify_reference")), session: Session = Depends(get_session)):
    ref = session.get(ResearchReference, ref_id)
    if not ref:
        raise HTTPException(status_code=404, detail="Reference not found.")
    ref.verification_status = VerificationStatus.VERIFIED_PRIMARY.value if payload.decision == "approve" else VerificationStatus.REJECTED.value
    session.add(ref)
    if payload.decision == "approve" and ref.submitted_by_user_id:
        rule = config.REWARD_RULES["reference_verified"]
        grant_action_reward(session, ref.submitted_by_user_id, "reference_verified", rule["xp"], rule["gp"], f"Verified reference: {ref.title}", f"ref-verify:{ref.id}", actor_user_id=user.id)
    record_audit(session, user.id, f"reference.{payload.decision}", "reference", str(ref.id), f"Reference '{ref.title}' -> {ref.verification_status}")
    session.commit()
    return {"status": ref.verification_status}


@router.post("/api/admin/quests/submissions/{qp_id}/review")
def admin_review_quest(qp_id: int, payload: ModerationActionRequest, user: User = Depends(require_permission("moderate:queue")), session: Session = Depends(get_session)):
    qp = session.get(QuestProgress, qp_id)
    if not qp:
        raise HTTPException(status_code=404, detail="Quest submission not found.")
    q = session.get(Quest, qp.quest_id)
    qp.status = "approved" if payload.decision == "approve" else "rejected"
    qp.reviewed_by_user_id = user.id
    qp.updated_at = utcnow()
    session.add(qp)
    if payload.decision == "approve" and q:
        grant_action_reward(session, qp.user_id, "quest_completed", q.xp_reward, q.gp_reward, f"Completed quest: {q.title}", f"quest:{q.id}:{qp.user_id}", domain=q.domain, actor_user_id=user.id)
    record_audit(session, user.id, f"quest.{payload.decision}", "quest_progress", str(qp.id), f"Quest submission -> {qp.status}")
    session.commit()
    return {"status": qp.status}


@router.post("/api/admin/reports/{report_id}/resolve")
def admin_resolve_report(report_id: int, payload: ModerationActionRequest, user: User = Depends(require_permission("moderate:reports")), session: Session = Depends(get_session)):
    rep = session.get(Report, report_id)
    if not rep:
        raise HTTPException(status_code=404, detail="Report not found.")
    rep.status = ReportStatus.RESOLVED.value if payload.decision in ("approve", "resolve") else ReportStatus.DISMISSED.value
    rep.resolution_note = payload.note.strip()
    rep.resolved_by_user_id = user.id
    rep.resolved_at = utcnow()
    session.add(rep)
    record_audit(session, user.id, f"report.{rep.status}", "report", str(rep.id), rep.resolution_note or rep.reason)
    session.commit()
    return {"status": rep.status}


@router.get("/api/admin/users")
def admin_users(user: User = Depends(require_permission("admin:users")), session: Session = Depends(get_session)):
    return [to_user_read(u, session).model_dump() for u in session.exec(select(User)).all()]


@router.patch("/api/admin/users/{target_id}/role")
def admin_update_role(target_id: int, payload: RoleUpdateRequest, user: User = Depends(require_permission("admin:roles")), session: Session = Depends(get_session)):
    target = session.get(User, target_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    old_role = target.role
    target.role = payload.role.value
    session.add(target)
    record_audit(session, user.id, "user.role_changed", "user", str(target.id), f"@{target.username}: {old_role} -> {target.role}")
    session.commit()
    return to_user_read(target, session).model_dump()


@router.post("/api/admin/quests", status_code=201)
def admin_create_quest(payload: QuestCreateRequest, user: User = Depends(require_permission("admin:quests")), session: Session = Depends(get_session)):
    q = Quest(slug=slugify(payload.title), **payload.model_dump(), status=QuestStatus.ACTIVE.value)
    session.add(q)
    record_audit(session, user.id, "quest.created", "quest", q.slug, f"Created quest '{q.title}'")
    session.commit()
    session.refresh(q)
    return q


@router.post("/api/admin/rewards", status_code=201)
def admin_create_reward(payload: RewardCreateRequest, user: User = Depends(require_permission("admin:rewards")), session: Session = Depends(get_session)):
    r = RewardItem(slug=slugify(payload.title), **payload.model_dump())
    session.add(r)
    record_audit(session, user.id, "reward.created", "reward", r.slug, f"Created reward '{r.title}'")
    session.commit()
    session.refresh(r)
    return r


@router.get("/api/admin/audit-logs")
def admin_audit_logs(user: User = Depends(require_permission("admin:audit")), session: Session = Depends(get_session)):
    rows = sorted(session.exec(select(AuditLog)).all(), key=lambda a: a.id or 0, reverse=True)
    return [{"id": a.id, "actor_user_id": a.actor_user_id, "action": a.action, "target_type": a.target_type, "target_id": a.target_id, "summary": a.summary, "created_at": a.created_at.isoformat()} for a in rows[:80]]
