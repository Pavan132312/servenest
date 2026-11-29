from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import get_current_user, require_csrf, require_worker
from app.models import Review, User, WorkerProfile
from app.schemas import WorkerOut, WorkerProfileUpdate

router = APIRouter(prefix="/workers", tags=["workers"])


def _worker_statement():
    ratings = (
        select(
            Review.worker_id.label("worker_id"),
            func.avg(Review.rating).label("rating"),
            func.count(Review.id).label("review_count"),
        )
        .group_by(Review.worker_id)
        .subquery()
    )
    return (
        select(User, WorkerProfile, ratings.c.rating, ratings.c.review_count)
        .join(WorkerProfile, WorkerProfile.user_id == User.id)
        .outerjoin(ratings, ratings.c.worker_id == User.id)
        .where(User.role == "worker", User.is_active.is_(True), WorkerProfile.approved.is_(True))
    )


def _worker_out(user: User, profile: WorkerProfile, rating=None, review_count=None) -> WorkerOut:
    return WorkerOut(
        id=user.id,
        name=user.name,
        city=user.city or "",
        service=profile.service,
        experience=profile.experience,
        hourly_rate=profile.hourly_rate,
        about=profile.about,
        available=profile.available,
        approved=profile.approved,
        rating=float(rating) if rating is not None else None,
        review_count=int(review_count or 0),
    )


@router.get("", response_model=list[WorkerOut])
def list_workers(
    service: str | None = Query(default=None, max_length=48),
    city: str | None = Query(default=None, max_length=80),
    available: bool | None = None,
    db: Session = Depends(get_db),
):
    statement = _worker_statement()
    if service:
        statement = statement.where(WorkerProfile.service == service)
    if city:
        statement = statement.where(func.lower(User.city) == city.strip().lower())
    if available is not None:
        statement = statement.where(WorkerProfile.available.is_(available))
    rows = db.execute(statement.order_by(User.name.asc())).all()
    return [_worker_out(*row) for row in rows]


@router.get("/me/profile", response_model=WorkerOut)
def my_worker_profile(
    user: User = Depends(require_worker),
    db: Session = Depends(get_db),
):
    row = db.execute(_worker_statement().where(User.id == user.id)).first()
    if row:
        return _worker_out(*row)
    profile = db.get(WorkerProfile, user.id)
    if not profile:
        raise HTTPException(status_code=404, detail="Worker profile not found")
    return _worker_out(user, profile)


@router.patch("/me/profile", response_model=WorkerOut, dependencies=[Depends(require_csrf)])
def update_worker_profile(
    payload: WorkerProfileUpdate,
    user: User = Depends(require_worker),
    db: Session = Depends(get_db),
):
    profile = db.get(WorkerProfile, user.id)
    if not profile:
        raise HTTPException(status_code=404, detail="Worker profile not found")

    needs_reapproval = profile.service != payload.service or user.city != payload.city
    user.name = payload.name
    user.phone = payload.phone
    user.city = payload.city
    profile.service = payload.service
    profile.experience = payload.experience
    profile.hourly_rate = payload.hourly_rate
    profile.about = payload.about
    profile.available = payload.available
    if needs_reapproval:
        profile.approved = False
    db.commit()
    db.refresh(user)
    db.refresh(profile)
    return _worker_out(user, profile)


@router.get("/{worker_id}", response_model=WorkerOut)
def get_worker(worker_id: str, db: Session = Depends(get_db)):
    row = db.execute(_worker_statement().where(User.id == worker_id)).first()
    if not row:
        raise HTTPException(status_code=404, detail="Worker not found")
    return _worker_out(*row)
