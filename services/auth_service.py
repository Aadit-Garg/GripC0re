from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, Request, Response
from sqlmodel import Session, select

import config
from database import get_session
from models import AuditLog, AuthToken, DevEmailOutbox, User, UserProfile, UserSession, utcnow
from security import generate_token, has_permission, hash_token


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def ensure_profile(session: Session, user: User) -> UserProfile:
    profile = session.exec(select(UserProfile).where(UserProfile.user_id == user.id)).first()
    if not profile:
        profile = UserProfile(
            user_id=user.id,
            display_name=user.username,
            bio="",
            interests=[],
            expertise=[],
            links=[],
        )
        session.add(profile)
        session.flush()
    return profile


def create_session_cookie(session: Session, user: User, request: Request, response: Response) -> UserSession:
    raw = generate_token(32)
    expires = utcnow() + timedelta(hours=config.SESSION_TTL_HOURS)
    user_session = UserSession(
        user_id=user.id,
        token_hash=hash_token(raw),
        user_agent=(request.headers.get("user-agent") or "")[:240],
        ip_address=(request.client.host if request.client else ""),
        expires_at=expires,
    )
    user.last_login_at = utcnow()
    session.add(user_session)
    session.add(user)
    session.commit()
    session.refresh(user_session)

    response.set_cookie(
        key=config.SESSION_COOKIE_NAME,
        value=raw,
        httponly=True,
        secure=config.COOKIE_SECURE,
        samesite=config.COOKIE_SAMESITE,
        max_age=config.SESSION_TTL_HOURS * 3600,
        path="/",
    )
    return user_session


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(key=config.SESSION_COOKIE_NAME, path="/")


def revoke_session_by_cookie(session: Session, request: Request) -> None:
    raw = request.cookies.get(config.SESSION_COOKIE_NAME)
    if not raw:
        return
    hashed = hash_token(raw)
    sess = session.exec(select(UserSession).where(UserSession.token_hash == hashed)).first()
    if sess and sess.revoked_at is None:
        sess.revoked_at = utcnow()
        session.add(sess)
        session.commit()


def get_current_session_row(request: Request, session: Session = Depends(get_session)) -> Optional[UserSession]:
    raw = request.cookies.get(config.SESSION_COOKIE_NAME)
    if not raw:
        return None
    sess = session.exec(select(UserSession).where(UserSession.token_hash == hash_token(raw))).first()
    if not sess or sess.revoked_at is not None:
        return None
    expires = _ensure_utc(sess.expires_at)
    if expires and expires < utcnow():
        return None
    return sess


def get_current_user_optional(request: Request, session: Session = Depends(get_session)) -> Optional[User]:
    sess = get_current_session_row(request, session)
    if not sess:
        return None
    user = session.get(User, sess.user_id)
    if not user or not user.is_active or user.is_suspended:
        return None
    return user


def require_user(user: Optional[User] = Depends(get_current_user_optional)) -> User:
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required. Please sign in.")
    return user


def require_permission(permission: str):
    def _dep(user: User = Depends(require_user)) -> User:
        if not has_permission(user.role, permission):
            raise HTTPException(status_code=403, detail=f"Missing required permission: {permission}")
        return user
    return _dep


def issue_auth_token(session: Session, user: User, purpose: str, ttl_hours: int = 24) -> str:
    raw = generate_token(24)
    tok = AuthToken(
        user_id=user.id,
        purpose=purpose,
        token_hash=hash_token(raw),
        expires_at=utcnow() + timedelta(hours=ttl_hours),
    )
    session.add(tok)

    if config.DEV_EMAIL_OUTBOX:
        route = "verify-email" if purpose == "email_verify" else "reset-password"
        subject = "Verify your GripC0re email" if purpose == "email_verify" else "Reset your GripC0re password"
        session.add(
            DevEmailOutbox(
                recipient_email=user.email,
                subject=subject,
                purpose=purpose,
                preview_token=raw,
                action_url=f"#/{route}?token={raw}",
            )
        )
    session.commit()
    return raw


def consume_auth_token(session: Session, raw_token: str, purpose: str) -> User:
    hashed = hash_token(raw_token.strip())
    tok = session.exec(
        select(AuthToken).where(
            AuthToken.token_hash == hashed,
            AuthToken.purpose == purpose,
        )
    ).first()
    if not tok or tok.used_at is not None:
        raise HTTPException(status_code=400, detail="Invalid or already-used token.")
    expires = _ensure_utc(tok.expires_at)
    if expires and expires < utcnow():
        raise HTTPException(status_code=400, detail="Token has expired.")
    user = session.get(User, tok.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Account not found.")
    tok.used_at = utcnow()
    session.add(tok)
    return user


def record_audit(
    session: Session,
    actor_user_id: Optional[int],
    action: str,
    target_type: str,
    target_id: str,
    summary: str,
    details: Optional[dict] = None,
) -> None:
    session.add(
        AuditLog(
            actor_user_id=actor_user_id,
            action=action,
            target_type=target_type,
            target_id=str(target_id),
            summary=summary,
            details=details or {},
        )
    )
