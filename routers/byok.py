"""BYOK AI credential management, validation, research assist, and usage history."""

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

import config
from database import get_session
from models import AIUsageRecord, EngineeringProblem, ProviderCredential, User
from routers.common import rate_limit
from schemas import BYOKAssistRequest, BYOKSaveRequest
from services.auth_service import record_audit, require_permission
from services.byok_service import (
    PROVIDER_CATALOG,
    run_byok_assist,
    save_credential,
    validate_saved_credential,
)

router = APIRouter(tags=["byok"])


@router.get("/api/byok/providers")
def byok_providers():
    return PROVIDER_CATALOG


@router.get("/api/byok/credentials")
def list_byok_credentials(user: User = Depends(require_permission("use:byok")), session: Session = Depends(get_session)):
    creds = session.exec(select(ProviderCredential).where(ProviderCredential.user_id == user.id)).all()
    return [
        {
            "provider": c.provider,
            "key_mask": c.key_mask,
            "preferred_model": c.preferred_model,
            "status": c.status,
            "last_validated_at": c.last_validated_at.isoformat() if c.last_validated_at else None,
            "last_error": c.last_error,
            "updated_at": c.updated_at.isoformat(),
        }
        for c in creds
    ]


@router.post("/api/byok/credentials")
def upsert_byok_credential(payload: BYOKSaveRequest, user: User = Depends(require_permission("use:byok")), session: Session = Depends(get_session)):
    cred = save_credential(session, user.id, payload.provider.value, payload.api_key, payload.preferred_model)
    record_audit(session, user.id, "byok.key_saved", "provider_credential", cred.provider, f"Saved masked {cred.provider} key ({cred.key_mask})")
    session.commit()
    return {
        "provider": cred.provider,
        "key_mask": cred.key_mask,
        "preferred_model": cred.preferred_model,
        "status": cred.status,
    }


@router.post("/api/byok/credentials/{provider}/validate")
def validate_byok_credential(provider: str, user: User = Depends(require_permission("use:byok")), session: Session = Depends(get_session)):
    rate_limit(f"byok-val:{user.id}", config.AI_RATE_LIMIT_MAX, config.AI_RATE_LIMIT_WINDOW_S)
    cred = validate_saved_credential(session, user.id, provider)
    return {"provider": cred.provider, "status": cred.status, "last_error": cred.last_error, "last_validated_at": cred.last_validated_at.isoformat() if cred.last_validated_at else None}


@router.delete("/api/byok/credentials/{provider}", status_code=204)
def delete_byok_credential(provider: str, user: User = Depends(require_permission("use:byok")), session: Session = Depends(get_session)):
    cred = session.exec(select(ProviderCredential).where(ProviderCredential.user_id == user.id, ProviderCredential.provider == provider)).first()
    if not cred:
        raise HTTPException(status_code=404, detail="Credential not found.")
    session.delete(cred)
    record_audit(session, user.id, "byok.key_deleted", "provider_credential", provider, f"Removed {provider} key")
    session.commit()
    return None


@router.post("/api/byok/assist")
def byok_assist(payload: BYOKAssistRequest, user: User = Depends(require_permission("use:byok")), session: Session = Depends(get_session)):
    rate_limit(f"byok-use:{user.id}", config.AI_RATE_LIMIT_MAX, config.AI_RATE_LIMIT_WINDOW_S)
    context_prefix = ""
    if payload.problem_slug:
        prob = session.exec(select(EngineeringProblem).where(EngineeringProblem.slug == payload.problem_slug)).first()
        if prob:
            context_prefix = f"Context Problem: {prob.title}\nDomain: {prob.domain}\nStatement: {prob.statement}\nOpen questions: {'; '.join(prob.open_questions or [])}\n\n"
    full_prompt = f"{context_prefix}Task ({payload.task_type}): {payload.prompt}"
    result, usage = run_byok_assist(session, user.id, payload.provider.value, payload.task_type, full_prompt, payload.model_override)
    return {
        "text": result.text,
        "provider": result.provider,
        "model": result.model,
        "input_tokens": result.input_tokens,
        "output_tokens": result.output_tokens,
        "estimated_cost_usd": usage.estimated_cost_usd,
        "latency_ms": result.latency_ms,
        "disclaimer": "AI-generated suggestion using your own API key — verify against primary sources before treating as established fact.",
    }


@router.get("/api/byok/usage")
def byok_usage(user: User = Depends(require_permission("use:byok")), session: Session = Depends(get_session)):
    rows = sorted(session.exec(select(AIUsageRecord).where(AIUsageRecord.user_id == user.id)).all(), key=lambda r: r.id or 0, reverse=True)
    return [
        {
            "id": r.id,
            "provider": r.provider,
            "model": r.model,
            "task_type": r.task_type,
            "input_tokens": r.input_tokens,
            "output_tokens": r.output_tokens,
            "estimated_cost_usd": r.estimated_cost_usd,
            "latency_ms": r.latency_ms,
            "status": r.status,
            "error_message": r.error_message,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows[:40]
    ]
