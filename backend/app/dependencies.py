from datetime import timedelta
from typing import Callable

from fastapi import Depends, HTTPException, Request, Response, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.models import AuthSession, User
from app.security import new_csrf_token, new_session_token, require_same_origin, token_digest, utcnow


def cookie_name() -> str:
    return "__Host-servesession" if get_settings().is_production else "servesession"


def _set_session_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=cookie_name(),
        value=token,
        max_age=settings.session_hours * 60 * 60,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=cookie_name(),
        path="/",
        secure=get_settings().cookie_secure,
        httponly=True,
        samesite="lax",
    )


def _read_session(request: Request, db: Session) -> AuthSession | None:
    raw_token = request.cookies.get(cookie_name())
    if not raw_token:
        return None
    row = db.get(AuthSession, token_digest(raw_token))
    if not row or row.expires_at <= utcnow():
        if row:
            db.delete(row)
            db.commit()
        return None
    return row


def get_or_create_csrf_session(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthSession:
    row = _read_session(request, db)
    if row:
        return row

    raw_token = new_session_token()
    csrf_token = new_csrf_token()
    row = AuthSession(
        token_hash=token_digest(raw_token),
        csrf_token=csrf_token,
        user_id=None,
        created_at=utcnow(),
        expires_at=utcnow() + timedelta(minutes=30),
    )
    db.add(row)
    db.commit()
    _set_session_cookie(response, raw_token)
    return row


def require_csrf(
    request: Request,
    db: Session = Depends(get_db),
) -> AuthSession:
    require_same_origin(request)
    row = _read_session(request, db)
    presented_token = request.headers.get("x-csrf-token", "")
    if not row or not presented_token or presented_token != row.csrf_token:
        raise HTTPException(status_code=403, detail="CSRF validation failed")
    return row


def get_current_session(
    request: Request,
    db: Session = Depends(get_db),
) -> AuthSession:
    row = _read_session(request, db)
    if not row or not row.user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in required")
    return row


def get_current_user(
    auth_session: AuthSession = Depends(get_current_session),
    db: Session = Depends(get_db),
) -> User:
    user = db.get(User, auth_session.user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in required")
    return user


def require_role(role: str) -> Callable:
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role != role:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
        return user

    return dependency


require_user = require_role("user")
require_worker = require_role("worker")
require_admin = require_role("admin")


def rotate_session(
    db: Session,
    response: Response,
    previous: AuthSession | None,
    user_id: str,
) -> str:
    if previous:
        db.execute(delete(AuthSession).where(AuthSession.token_hash == previous.token_hash))

    raw_token = new_session_token()
    csrf_token = new_csrf_token()
    db.add(
        AuthSession(
            token_hash=token_digest(raw_token),
            csrf_token=csrf_token,
            user_id=user_id,
            created_at=utcnow(),
            expires_at=utcnow() + timedelta(hours=get_settings().session_hours),
        )
    )
    db.commit()
    _set_session_cookie(response, raw_token)
    return csrf_token
