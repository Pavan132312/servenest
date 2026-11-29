import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit

from fastapi import HTTPException, Request, status
from pwdlib import PasswordHash
from sqlalchemy import case, select
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import AuthRateLimit

password_hash = PasswordHash.recommended()
_dummy_password_hash = password_hash.hash(secrets.token_urlsafe(32))


def utcnow() -> datetime:
    # MySQL DATETIME stores naive values; the application treats them as UTC.
    return datetime.now(UTC).replace(tzinfo=None)


def new_session_token() -> str:
    return secrets.token_urlsafe(48)


def new_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def hash_password(raw_password: str) -> str:
    if len(raw_password) < 12 or len(raw_password.encode("utf-8")) > 1024:
        raise ValueError("Password must contain at least 12 characters and no more than 1024 bytes")
    return password_hash.hash(raw_password)


def verify_password(raw_password: str, stored_hash: str | None) -> bool:
    candidate = stored_hash or _dummy_password_hash
    try:
        return password_hash.verify(raw_password, candidate) and stored_hash is not None
    except Exception:
        return False


def hmac_key(value: str) -> str:
    secret = get_settings().app_secret_key.get_secret_value().encode("utf-8")
    return hmac.new(secret, value.encode("utf-8"), hashlib.sha256).hexdigest()


def rate_limit_keys(email: str, client_ip: str) -> tuple[str, str]:
    return hmac_key(f"email:{email}"), hmac_key(f"ip:{client_ip}")


def check_login_rate_limit(db: Session, email: str, client_ip: str) -> tuple[str, str]:
    email_key, ip_key = rate_limit_keys(email, client_ip)
    now = utcnow()
    cutoff = now - timedelta(minutes=15)
    rows = db.scalars(select(AuthRateLimit).where(AuthRateLimit.key_hash.in_([email_key, ip_key]))).all()
    limits = {email_key: 8, ip_key: 60}
    for row in rows:
        if row.window_started_at > cutoff and row.attempts >= limits[row.key_hash]:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many sign-in attempts. Try again in 15 minutes.",
            )
    return email_key, ip_key


def record_login_failure(db: Session, keys: tuple[str, str]) -> None:
    now = utcnow()
    cutoff = now - timedelta(minutes=15)
    for key in keys:
        statement = mysql_insert(AuthRateLimit).values(
            key_hash=key,
            window_started_at=now,
            attempts=1,
        )
        statement = statement.on_duplicate_key_update(
            attempts=case(
                (AuthRateLimit.window_started_at <= cutoff, 1),
                else_=AuthRateLimit.attempts + 1,
            ),
            window_started_at=case(
                (AuthRateLimit.window_started_at <= cutoff, now),
                else_=AuthRateLimit.window_started_at,
            ),
        )
        db.execute(statement)
    db.commit()


def clear_email_failures(db: Session, email_key: str) -> None:
    row = db.get(AuthRateLimit, email_key)
    if row:
        db.delete(row)
        db.commit()


def require_same_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    expected = urlsplit(get_settings().app_origin)
    actual = urlsplit(origin or "")
    if not origin or (actual.scheme, actual.netloc) != (expected.scheme, expected.netloc):
        raise HTTPException(status_code=403, detail="Request origin is not allowed")
