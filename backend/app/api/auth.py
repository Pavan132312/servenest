from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.dependencies import (
    clear_session_cookie,
    get_current_session,
    get_current_user,
    get_or_create_csrf_session,
    require_csrf,
    rotate_session,
)
from app.db import get_db
from app.models import AuthSession, User, WorkerProfile
from app.schemas import LoginIn, RegisterIn, UserOut
from app.security import (
    check_login_rate_limit,
    clear_email_failures,
    hash_password,
    record_login_failure,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["authentication"])


def _public_user(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        city=user.city,
        phone=user.phone,
        address=user.address,
    )


@router.get("/csrf")
def csrf_token(session: AuthSession = Depends(get_or_create_csrf_session)):
    return {"csrf_token": session.csrf_token}


@router.get("/me", response_model=UserOut)
def current_user(user: User = Depends(get_current_user)):
    return _public_user(user)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterIn,
    response: Response,
    csrf_session: AuthSession = Depends(require_csrf),
    db: Session = Depends(get_db),
):
    if payload.role == "worker" and not all(
        [payload.service, payload.experience, payload.hourly_rate]
    ):
        raise HTTPException(status_code=422, detail="Complete all worker profile fields")

    try:
        stored_hash = hash_password(payload.password.get_secret_value())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    user = User(
        name=payload.name,
        email=str(payload.email).lower(),
        password_hash=stored_hash,
        role=payload.role,
        phone=payload.phone,
        city=payload.city,
        address=payload.address if payload.role == "user" else None,
    )
    db.add(user)
    try:
        db.flush()
        if payload.role == "worker":
            db.add(
                WorkerProfile(
                    user_id=user.id,
                    service=payload.service,
                    experience=payload.experience,
                    hourly_rate=payload.hourly_rate,
                    about=payload.about,
                    available=True,
                    approved=False,
                )
            )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Unable to create this account") from exc

    csrf = rotate_session(db, response, csrf_session, user.id)
    return {"user": _public_user(user), "csrf_token": csrf}


@router.post("/login")
def login(
    payload: LoginIn,
    request: Request,
    response: Response,
    csrf_session: AuthSession = Depends(require_csrf),
    db: Session = Depends(get_db),
):
    email = str(payload.email).lower()
    client_ip = request.client.host if request.client else "unknown"
    rate_keys = check_login_rate_limit(db, email, client_ip)
    user = db.scalar(select(User).where(User.email == email))
    raw_password = payload.password.get_secret_value()
    password_ok = verify_password(raw_password, user.password_hash if user else None)

    if not user or not user.is_active or not password_ok:
        record_login_failure(db, rate_keys)
        raise HTTPException(status_code=401, detail="Invalid email or password")

    clear_email_failures(db, rate_keys[0])
    csrf = rotate_session(db, response, csrf_session, user.id)
    return {"user": _public_user(user), "csrf_token": csrf}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    csrf_session: AuthSession = Depends(require_csrf),
    auth_session: AuthSession = Depends(get_current_session),
    db: Session = Depends(get_db),
):
    db.delete(auth_session)
    db.commit()
    clear_session_cookie(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
