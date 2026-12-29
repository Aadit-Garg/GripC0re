"""Dossiers (problems), visuals, references, experiments, signals, connections, spark, and trays."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

import config
from database import get_session
from grip_graphics import render_svg, validate_spec
from models import (
    DossierVisual,
    EngineeringProblem,
    ExperimentPath,
    FeedItem,
    ProblemConnection,
    ResearchReference,
    Tray,
    TrayItem,
    User,
    UserProfile,
    VerificationStatus,
    utcnow,
)
from routers.common import (
    build_problem_summary,
    connection_counts,
    count_words,
    to_signal_read,
    to_tray_read,
    unique_problem_slug,
)
from schemas import (
    ApproachRead,
    ConnectionItemRead,
    DossierVisualCreate,
    DossierVisualRead,
    ExperimentCreate,
    ExperimentRead,
    ProblemCreate,
    ProblemDetailRead,
    ProblemSummaryRead,
    ReferenceCreate,
    ReferenceRead,
    SignalCreate,
    SignalRead,
    TrayCreate,
    TrayItemCreate,
    TrayItemUpdate,
    TrayRead,
    TrayUpdate,
)
from security import has_permission
from services.auth_service import get_current_user_optional, require_permission, require_user
from services.rewards_service import grant_action_reward

router = APIRouter(tags=["dossiers"])


def _user_prefs(session: Session, user: Optional[User]) -> tuple[set[str], Optional[str]]:
    if user is None:
        return set(), None
    prof = session.exec(select(UserProfile).where(UserProfile.user_id == user.id)).first()
    if not prof:
        return set(), None
    interests = {s.strip().lower() for s in (prof.interests or []) if s.strip()}
    return interests, (prof.preferred_scope or None)


@router.get("/api/problems", response_model=list[ProblemSummaryRead])
def list_problems(
    domain: Optional[str] = Query(default=None),
    epistemic_status: Optional[str] = Query(default=None),
    scope_level: Optional[str] = Query(default=None),
    card_type: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    personalized: bool = Query(default=False),
    user: Optional[User] = Depends(get_current_user_optional),
    session: Session = Depends(get_session),
):
    problems = session.exec(select(EngineeringProblem)).all()
    conn_counts = connection_counts(session)
    if domain:
        problems = [p for p in problems if p.domain.lower() == domain.lower()]
    if epistemic_status:
        problems = [p for p in problems if p.epistemic_status == epistemic_status]
    if scope_level:
        problems = [p for p in problems if p.scope_level == scope_level]
    if q:
        n = q.strip().lower()
        problems = [
            p for p in problems
            if n in p.title.lower() or n in p.statement.lower() or n in p.domain.lower()
            or any(n in sd.lower() for sd in (p.subdomains or []))
            or any(n in qi.lower() for qi in (p.open_questions or []))
        ]
    out = [build_problem_summary(session, p, conn_counts) for p in problems]
    if card_type:
        out = [s for s in out if card_type in s.signal_types]
    if personalized and user is not None:
        interests, pref_scope = _user_prefs(session, user)

        def _score(s: ProblemSummaryRead) -> int:
            score = 0
            if s.domain.lower() in interests:
                score += 3
            if any(sd.lower() in interests for sd in (s.subdomains or [])):
                score += 2
            if pref_scope and s.scope_level.lower() == pref_scope.lower():
                score += 1
            return score

        out.sort(key=lambda s: (-_score(s), not s.is_featured, -s.verified_reference_count, s.title))
    else:
        out.sort(key=lambda s: (not s.is_featured, -s.verified_reference_count, s.title))
    return out


@router.post("/api/problems", response_model=ProblemDetailRead, status_code=201)
def create_problem(
    payload: ProblemCreate,
    user: User = Depends(require_permission("write:problem")),
    session: Session = Depends(get_session),
):
    summary_words = count_words(payload.statement)
    if summary_words > config.DOSSIER_SUMMARY_MAX_WORDS:
        raise HTTPException(
            status_code=422,
            detail=f"Overview summary exceeds {config.DOSSIER_SUMMARY_MAX_WORDS} words ({summary_words} words). Keep summaries concise.",
        )
    total_words = count_words(
        payload.statement,
        payload.background,
        payload.why_it_matters,
        " ".join(payload.known_limitations or []),
        " ".join(payload.open_questions or []),
    )
    if total_words > config.DOSSIER_WORD_HARD_MAX:
        raise HTTPException(
            status_code=422,
            detail=f"Dossier exceeds the {config.DOSSIER_WORD_HARD_MAX}-word briefing limit ({total_words} words). Split deep topics into linked dossiers.",
        )

    slug = unique_problem_slug(session, payload.title)
    now = utcnow()
    p = EngineeringProblem(
        slug=slug,
        title=payload.title.strip(),
        domain=payload.domain.strip(),
        subdomains=[s.strip() for s in payload.subdomains if s.strip()],
        statement=payload.statement.strip(),
        background=payload.background.strip(),
        why_it_matters=payload.why_it_matters.strip(),
        known_limitations=[s.strip() for s in payload.known_limitations if s.strip()],
        open_questions=[s.strip() for s in payload.open_questions if s.strip()],
        epistemic_status=payload.epistemic_status.value,
        scope_level=payload.scope_level.value,
        status=payload.status.value,
        author_user_id=user.id,
        created_at=now,
        updated_at=now,
    )
    session.add(p)
    session.flush()
    rule = config.REWARD_RULES["problem_submitted"]
    grant_action_reward(session, user.id, "problem_submitted", rule["xp"], rule["gp"], f"Logged problem: {p.title}", f"problem:{p.id}", domain=p.domain, actor_user_id=user.id)
    session.commit()
    return get_problem(p.slug, session)


@router.get("/api/problems/{slug}", response_model=ProblemDetailRead)
def get_problem(slug: str, session: Session = Depends(get_session)):
    p = session.exec(select(EngineeringProblem).where(EngineeringProblem.slug == slug)).first()
    if not p:
        raise HTTPException(status_code=404, detail="Problem not found")
    all_p = {x.id: x for x in session.exec(select(EngineeringProblem)).all()}
    summary = build_problem_summary(session, p, connection_counts(session))
    edges = session.exec(select(ProblemConnection).where((ProblemConnection.source_problem_id == p.id) | (ProblemConnection.target_problem_id == p.id))).all()
    conns = []
    for e in edges:
        other = all_p.get(e.target_problem_id if e.source_problem_id == p.id else e.source_problem_id)
        if not other:
            continue
        conns.append(ConnectionItemRead(
            id=e.id,
            direction="outgoing" if e.source_problem_id == p.id else "incoming",
            relationship_type=e.relationship_type,
            rationale=e.rationale,
            shared_concept=e.shared_concept,
            related_slug=other.slug,
            related_title=other.title,
            related_domain=other.domain,
        ))
    visual_rows = sorted(
        session.exec(select(DossierVisual).where(DossierVisual.problem_id == p.id)).all(),
        key=lambda v: (v.order_index, v.id or 0),
    )
    visuals_out = [
        DossierVisualRead(id=v.id, placement=v.placement, spec_json=v.spec_json, svg=render_svg(v.spec_json), order_index=v.order_index)
        for v in visual_rows
    ]
    total_words = count_words(
        p.statement,
        p.background,
        p.why_it_matters,
        " ".join(p.known_limitations or []),
        " ".join(p.open_questions or []),
    )
    return ProblemDetailRead(
        **summary.model_dump(),
        background=p.background,
        why_it_matters=p.why_it_matters,
        known_limitations=list(p.known_limitations or []),
        open_questions=list(p.open_questions or []),
        word_count=total_words,
        word_hard_max=config.DOSSIER_WORD_HARD_MAX,
        created_at=p.created_at,
        visuals=visuals_out,
        approaches=[ApproachRead(id=a.id, name=a.name, summary=a.summary, maturity=a.maturity, strengths=list(a.strengths or []), limitations=list(a.limitations or []), source_url=a.source_url) for a in p.approaches],
        references=[ReferenceRead(id=r.id, problem_id=r.problem_id, title=r.title, source_type=r.source_type, authors_or_org=r.authors_or_org, year=r.year, identifier=r.identifier, url=r.url, verification_status=r.verification_status, epistemic_status=r.epistemic_status, note=r.note) for r in p.references],
        experiments=[ExperimentRead(id=e.id, problem_id=e.problem_id, title=e.title, objective=e.objective, effort_estimate=e.effort_estimate, hardware_requirements=list(e.hardware_requirements or []), software_requirements=list(e.software_requirements or []), methodology=e.methodology, success_metric=e.success_metric, risk_or_failure_mode=e.risk_or_failure_mode) for e in p.experiments],
        signals=[to_signal_read(s, all_p) for s in p.signals],
        connections=conns,
    )


@router.post("/api/problems/{slug}/visuals", response_model=DossierVisualRead, status_code=201)
def attach_dossier_visual(
    slug: str,
    payload: DossierVisualCreate,
    user: User = Depends(require_permission("write:problem")),
    session: Session = Depends(get_session),
):
    p = session.exec(select(EngineeringProblem).where(EngineeringProblem.slug == slug)).first()
    if not p:
        raise HTTPException(status_code=404, detail="Dossier not found.")
    try:
        spec = validate_spec(payload.spec)
        svg = render_svg(spec)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Invalid visual specification: {exc}") from exc

    existing = session.exec(select(DossierVisual).where(DossierVisual.problem_id == p.id)).all()
    row = DossierVisual(problem_id=p.id, placement=payload.placement, spec_json=spec.model_dump(by_alias=True), order_index=len(existing))
    session.add(row)
    p.updated_at = utcnow()
    session.add(p)
    session.commit()
    session.refresh(row)
    return DossierVisualRead(id=row.id, placement=row.placement, spec_json=row.spec_json, svg=svg, order_index=row.order_index)


@router.post("/api/problems/{slug}/references", response_model=ReferenceRead, status_code=201)
def add_reference(
    slug: str,
    payload: ReferenceCreate,
    user: User = Depends(require_permission("write:reference")),
    session: Session = Depends(get_session),
):
    p = session.exec(select(EngineeringProblem).where(EngineeringProblem.slug == slug)).first()
    if not p:
        raise HTTPException(status_code=404, detail="Problem not found")
    ref = ResearchReference(
        problem_id=p.id,
        submitted_by_user_id=user.id,
        title=payload.title.strip(),
        source_type=payload.source_type.value,
        authors_or_org=payload.authors_or_org.strip(),
        year=payload.year,
        identifier=payload.identifier.strip() if payload.identifier else None,
        url=payload.url,
        verification_status=VerificationStatus.NEEDS_REVIEW.value,
        epistemic_status=payload.epistemic_status.value,
        note=payload.note.strip(),
    )
    p.updated_at = utcnow()
    session.add(ref)
    session.add(p)
    session.commit()
    session.refresh(ref)
    return ReferenceRead(id=ref.id, problem_id=ref.problem_id, title=ref.title, source_type=ref.source_type, authors_or_org=ref.authors_or_org, year=ref.year, identifier=ref.identifier, url=ref.url, verification_status=ref.verification_status, epistemic_status=ref.epistemic_status, note=ref.note)


@router.post("/api/problems/{slug}/experiments", response_model=ExperimentRead, status_code=201)
def add_experiment(
    slug: str,
    payload: ExperimentCreate,
    user: User = Depends(require_permission("write:problem")),
    session: Session = Depends(get_session),
):
    p = session.exec(select(EngineeringProblem).where(EngineeringProblem.slug == slug)).first()
    if not p:
        raise HTTPException(status_code=404, detail="Problem not found")
    exp = ExperimentPath(
        problem_id=p.id,
        title=payload.title.strip(),
        objective=payload.objective.strip(),
        effort_estimate=payload.effort_estimate.strip(),
        hardware_requirements=[x.strip() for x in payload.hardware_requirements if x.strip()],
        software_requirements=[x.strip() for x in payload.software_requirements if x.strip()],
        methodology=payload.methodology.strip(),
        success_metric=payload.success_metric.strip(),
        risk_or_failure_mode=payload.risk_or_failure_mode.strip(),
    )
    p.updated_at = utcnow()
    session.add(exp)
    session.add(p)
    session.commit()
    session.refresh(exp)
    return ExperimentRead(id=exp.id, problem_id=exp.problem_id, title=exp.title, objective=exp.objective, effort_estimate=exp.effort_estimate, hardware_requirements=list(exp.hardware_requirements or []), software_requirements=list(exp.software_requirements or []), methodology=exp.methodology, success_metric=exp.success_metric, risk_or_failure_mode=exp.risk_or_failure_mode)


@router.get("/api/signals", response_model=list[SignalRead])
def list_signals(
    card_type: Optional[str] = Query(default=None),
    domain: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    personalized: bool = Query(default=False),
    user: Optional[User] = Depends(get_current_user_optional),
    session: Session = Depends(get_session),
):
    by_id = {p.id: p for p in session.exec(select(EngineeringProblem)).all()}
    out = [to_signal_read(s, by_id) for s in session.exec(select(FeedItem)).all()]
    if card_type:
        out = [s for s in out if s.card_type == card_type]
    if domain:
        out = [s for s in out if s.domain.lower() == domain.lower()]
    if q:
        n = q.strip().lower()
        out = [s for s in out if n in s.title.lower() or n in s.content_snippet.lower() or n in s.domain.lower()]
    if personalized and user is not None:
        interests, _ = _user_prefs(session, user)
        out.sort(key=lambda s: (0 if s.domain.lower() in interests else 1, -s.id))
    else:
        out.sort(key=lambda s: s.id, reverse=True)
    return out


@router.post("/api/signals", response_model=SignalRead, status_code=201)
def create_signal(
    payload: SignalCreate,
    user: User = Depends(require_permission("write:signal")),
    session: Session = Depends(get_session),
):
    problem_id, domain = None, payload.domain.strip()
    if payload.problem_slug:
        parent = session.exec(select(EngineeringProblem).where(EngineeringProblem.slug == payload.problem_slug)).first()
        if not parent:
            raise HTTPException(status_code=404, detail="Referenced problem not found")
        problem_id, domain = parent.id, parent.domain
    sig = FeedItem(
        problem_id=problem_id,
        author_user_id=user.id,
        title=payload.title.strip(),
        card_type=payload.card_type.value,
        domain=domain,
        source_url=payload.source_url,
        content_snippet=payload.content_snippet.strip(),
        highlight_terms=[t.strip() for t in payload.highlight_terms if t.strip()],
        epistemic_status=payload.epistemic_status.value,
        effort_tag=payload.effort_tag.strip() if payload.effort_tag else None,
        created_at=utcnow(),
    )
    session.add(sig)
    session.flush()
    rule = config.REWARD_RULES["signal_submitted"]
    grant_action_reward(session, user.id, "signal_submitted", rule["xp"], rule["gp"], f"Logged signal: {sig.title}", f"signal:{sig.id}", domain=domain, actor_user_id=user.id)
    session.commit()
    session.refresh(sig)
    by_id = {p.id: p for p in session.exec(select(EngineeringProblem)).all()}
    return to_signal_read(sig, by_id)


@router.get("/api/connections")
def get_connections(session: Session = Depends(get_session)):
    problems = session.exec(select(EngineeringProblem)).all()
    by_id = {p.id: p for p in problems}
    cc = connection_counts(session)
    edges = []
    for e in session.exec(select(ProblemConnection)).all():
        src, dst = by_id.get(e.source_problem_id), by_id.get(e.target_problem_id)
        if src and dst:
            edges.append({"id": e.id, "source_slug": src.slug, "source_title": src.title, "source_domain": src.domain, "target_slug": dst.slug, "target_title": dst.title, "target_domain": dst.domain, "relationship_type": e.relationship_type, "rationale": e.rationale, "shared_concept": e.shared_concept})
    return {
        "nodes": [{"id": p.id, "slug": p.slug, "title": p.title, "domain": p.domain, "epistemic_status": p.epistemic_status, "degree": cc.get(p.id, 0)} for p in problems],
        "edges": edges,
    }


@router.get("/api/spark", response_model=ProblemDetailRead)
def spark_problem(exclude: Optional[str] = Query(default=None), session: Session = Depends(get_session)):
    problems = session.exec(select(EngineeringProblem)).all()
    if not problems:
        raise HTTPException(status_code=404, detail="No problems in Atlas yet")
    excluded = {s.strip() for s in (exclude or "").split(",") if s.strip()}
    cands = [p for p in problems if p.slug not in excluded] or problems
    cc = connection_counts(session)
    cands.sort(key=lambda p: (-(cc.get(p.id, 0)), p.id))
    return get_problem(cands[len(excluded) % len(cands)].slug, session)


# ── Trays (Ownership-Aware) ──────────────────────────────────────────────────

@router.get("/api/trays", response_model=list[TrayRead])
def list_trays(
    user_id: Optional[int] = Query(default=None),
    user: Optional[User] = Depends(get_current_user_optional),
    session: Session = Depends(get_session),
):
    stmt = select(Tray)
    if user_id is not None:
        if user is None or (user.id != user_id and not has_permission(user.role, "admin:users")):
            raise HTTPException(status_code=403, detail="Cannot access another user's private trays.")
        stmt = stmt.where(Tray.user_id == user_id)
    elif user is not None:
        stmt = stmt.where((Tray.user_id == user.id) | (Tray.user_id == None))  # noqa: E711
    else:
        stmt = stmt.where(Tray.user_id == None)  # noqa: E711
    problems_by_id = {p.id: p for p in session.exec(select(EngineeringProblem)).all()}
    return [to_tray_read(session, t, problems_by_id) for t in session.exec(stmt).all()]


@router.post("/api/trays", response_model=TrayRead, status_code=201)
def create_tray(payload: TrayCreate, user: User = Depends(require_permission("write:tray")), session: Session = Depends(get_session)):
    tray = Tray(name=payload.name.strip(), description=(payload.description or "").strip(), user_id=user.id, created_at=utcnow())
    session.add(tray)
    session.commit()
    session.refresh(tray)
    return to_tray_read(session, tray, {})


@router.patch("/api/trays/{tray_id}", response_model=TrayRead)
def update_tray(tray_id: int, payload: TrayUpdate, user: User = Depends(require_user), session: Session = Depends(get_session)):
    tray = session.get(Tray, tray_id)
    if not tray or tray.user_id != user.id:
        raise HTTPException(status_code=404, detail="Tray not found.")
    if payload.name is not None:
        tray.name = payload.name.strip()
    if payload.description is not None:
        tray.description = payload.description.strip()
    session.add(tray)
    session.commit()
    session.refresh(tray)
    return to_tray_read(session, tray, {p.id: p for p in session.exec(select(EngineeringProblem)).all()})


@router.delete("/api/trays/{tray_id}", status_code=204)
def delete_tray(tray_id: int, user: User = Depends(require_user), session: Session = Depends(get_session)):
    tray = session.get(Tray, tray_id)
    if not tray or tray.user_id != user.id:
        raise HTTPException(status_code=404, detail="Tray not found.")
    session.delete(tray)
    session.commit()
    return None


@router.post("/api/trays/{tray_id}/items", response_model=TrayRead, status_code=201)
def add_tray_item(tray_id: int, payload: TrayItemCreate, user: User = Depends(require_user), session: Session = Depends(get_session)):
    tray = session.get(Tray, tray_id)
    if not tray or tray.user_id != user.id:
        raise HTTPException(status_code=404, detail="Tray not found.")
    prob = session.exec(select(EngineeringProblem).where(EngineeringProblem.slug == payload.problem_slug)).first()
    if not prob:
        raise HTTPException(status_code=404, detail="Problem not found.")
    existing = session.exec(select(TrayItem).where(TrayItem.tray_id == tray.id, TrayItem.problem_id == prob.id)).first()
    if existing:
        if payload.note.strip():
            existing.note = payload.note.strip()
            session.add(existing)
    else:
        session.add(TrayItem(tray_id=tray.id, problem_id=prob.id, note=payload.note.strip(), added_at=utcnow()))
    session.commit()
    return to_tray_read(session, tray, {p.id: p for p in session.exec(select(EngineeringProblem)).all()})


@router.patch("/api/trays/{tray_id}/items/{item_id}", response_model=TrayRead)
def update_tray_item(tray_id: int, item_id: int, payload: TrayItemUpdate, user: User = Depends(require_user), session: Session = Depends(get_session)):
    tray = session.get(Tray, tray_id)
    if not tray or tray.user_id != user.id:
        raise HTTPException(status_code=404, detail="Tray not found.")
    item = session.get(TrayItem, item_id)
    if not item or item.tray_id != tray_id:
        raise HTTPException(status_code=404, detail="Tray item not found.")
    item.note = payload.note.strip()
    session.add(item)
    session.commit()
    return to_tray_read(session, tray, {p.id: p for p in session.exec(select(EngineeringProblem)).all()})


@router.delete("/api/trays/{tray_id}/items/{item_id}", response_model=TrayRead)
def delete_tray_item(tray_id: int, item_id: int, user: User = Depends(require_user), session: Session = Depends(get_session)):
    tray = session.get(Tray, tray_id)
    if not tray or tray.user_id != user.id:
        raise HTTPException(status_code=404, detail="Tray not found.")
    item = session.get(TrayItem, item_id)
    if not item or item.tray_id != tray_id:
        raise HTTPException(status_code=404, detail="Tray item not found.")
    session.delete(item)
    session.commit()
    return to_tray_read(session, tray, {p.id: p for p in session.exec(select(EngineeringProblem)).all()})
