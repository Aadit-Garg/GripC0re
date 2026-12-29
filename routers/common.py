"""Shared router utilities for GripC0re API modules."""

import re
from typing import Optional

from fastapi import HTTPException
from sqlmodel import Session, select

from models import (
    EngineeringProblem,
    EpistemicStatus,
    ExperimentPath,
    FeedItem,
    Investigation,
    ProblemConnection,
    ProviderCredential,
    ResearchReference,
    Tray,
    TrayItem,
    User,
    UserRole,
    VerificationStatus,
)
from schemas import ProblemSummaryRead, SignalRead, TrayItemRead, TrayRead, UserRead
from security import rate_limiter


def rate_limit(key: str, max_req: int, window_s: int) -> None:
    if not rate_limiter.allow(key, max_req, window_s):
        raise HTTPException(status_code=429, detail="Too many requests. Please wait and try again.")


def slugify(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:80] or "item"


def count_words(*texts: str) -> int:
    return sum(len(re.findall(r"\S+", t or "")) for t in texts)


def unique_problem_slug(session: Session, title: str) -> str:
    base = slugify(title)
    cand, i = base, 2
    while session.exec(select(EngineeringProblem).where(EngineeringProblem.slug == cand)).first():
        cand = f"{base}-{i}"
        i += 1
    return cand


def unique_inv_slug(session: Session, title: str) -> str:
    base = slugify(title)
    cand, i = base, 2
    while session.exec(select(Investigation).where(Investigation.slug == cand)).first():
        cand = f"{base}-{i}"
        i += 1
    return cand


def to_user_read(user: User, session: Optional[Session] = None) -> UserRead:
    has_key = bool(user.API_key)
    provider = user.API_provider
    if session is not None:
        cred = session.exec(select(ProviderCredential).where(ProviderCredential.user_id == user.id)).first()
        if cred:
            has_key = True
            provider = cred.provider
    return UserRead(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role or UserRole.MEMBER.value,
        email_verified=bool(user.email_verified),
        is_suspended=bool(user.is_suspended),
        has_api_key=has_key,
        API_provider=provider,
        created_at=user.created_at,
    )


def connection_counts(session: Session) -> dict[int, int]:
    counts: dict[int, int] = {}
    for edge in session.exec(select(ProblemConnection)).all():
        counts[edge.source_problem_id] = counts.get(edge.source_problem_id, 0) + 1
        counts[edge.target_problem_id] = counts.get(edge.target_problem_id, 0) + 1
    return counts


def build_problem_summary(session: Session, p: EngineeringProblem, conn_counts: dict[int, int]) -> ProblemSummaryRead:
    refs = session.exec(select(ResearchReference).where(ResearchReference.problem_id == p.id)).all()
    exps = session.exec(select(ExperimentPath).where(ExperimentPath.problem_id == p.id)).all()
    sigs = session.exec(select(FeedItem).where(FeedItem.problem_id == p.id)).all()
    verified_refs = sum(
        1 for r in refs
        if r.verification_status in (VerificationStatus.VERIFIED_PRIMARY.value, VerificationStatus.VERIFIED_SECONDARY.value)
    )
    return ProblemSummaryRead(
        id=p.id,
        slug=p.slug,
        title=p.title,
        domain=p.domain,
        subdomains=list(p.subdomains or []),
        statement=p.statement,
        epistemic_status=p.epistemic_status,
        scope_level=p.scope_level,
        status=p.status,
        is_featured=p.is_featured,
        reference_count=len(refs),
        verified_reference_count=verified_refs,
        experiment_count=len(exps),
        signal_count=len(sigs),
        connection_count=conn_counts.get(p.id, 0),
        signal_types=sorted({s.card_type for s in sigs}),
        primary_open_question=(p.open_questions or [None])[0],
        updated_at=p.updated_at,
    )


def to_signal_read(sig: FeedItem, problems_by_id: dict[int, EngineeringProblem]) -> SignalRead:
    parent = problems_by_id.get(sig.problem_id) if sig.problem_id else None
    return SignalRead(
        id=sig.id,
        problem_id=sig.problem_id,
        problem_slug=parent.slug if parent else None,
        problem_title=parent.title if parent else None,
        title=sig.title,
        card_type=sig.card_type,
        domain=sig.domain or (parent.domain if parent else "General"),
        source_url=sig.source_url,
        content_snippet=sig.content_snippet,
        highlight_terms=list(sig.highlight_terms or []),
        epistemic_status=sig.epistemic_status or EpistemicStatus.INTERPRETATION.value,
        effort_tag=sig.effort_tag,
        created_at=sig.created_at,
    )


def to_tray_read(session: Session, tray: Tray, problems_by_id: dict[int, EngineeringProblem]) -> TrayRead:
    items_out = []
    for item in session.exec(select(TrayItem).where(TrayItem.tray_id == tray.id)).all():
        prob = problems_by_id.get(item.problem_id)
        if not prob:
            continue
        items_out.append(
            TrayItemRead(
                id=item.id,
                tray_id=item.tray_id,
                problem_id=item.problem_id,
                problem_slug=prob.slug,
                problem_title=prob.title,
                domain=prob.domain,
                epistemic_status=prob.epistemic_status,
                scope_level=prob.scope_level,
                note=item.note,
                added_at=item.added_at,
            )
        )
    return TrayRead(
        id=tray.id,
        name=tray.name,
        description=tray.description or "",
        user_id=tray.user_id,
        created_at=tray.created_at,
        items=items_out,
    )


def investigation_to_dict(inv: Investigation, users_by_id: dict[int, User], problems_by_id: dict[int, EngineeringProblem]) -> dict:
    author = users_by_id.get(inv.author_user_id)
    prob = problems_by_id.get(inv.problem_id) if inv.problem_id else None
    return {
        "id": inv.id,
        "slug": inv.slug,
        "title": inv.title,
        "domain": inv.domain,
        "author_username": author.username if author else "unknown",
        "author_user_id": inv.author_user_id,
        "problem_slug": prob.slug if prob else None,
        "problem_title": prob.title if prob else None,
        "objective": inv.objective,
        "hypothesis": inv.hypothesis,
        "methodology": inv.methodology,
        "tools_components": list(inv.tools_components or []),
        "implementation": inv.implementation,
        "results": inv.results,
        "failures": inv.failures,
        "observations": inv.observations,
        "references": list(inv.references or []),
        "conclusions": inv.conclusions,
        "future_possibilities": inv.future_possibilities,
        "status": inv.status,
        "review_note": inv.review_note,
        "created_at": inv.created_at.isoformat() if inv.created_at else None,
        "updated_at": inv.updated_at.isoformat() if inv.updated_at else None,
    }
