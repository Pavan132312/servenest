from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import require_csrf, require_user, require_worker
from app.models import Booking, Review, User, WorkerProfile
from app.schemas import BookingCreate, BookingOut, BookingStatusUpdate, ReviewCreate, ReviewOut

router = APIRouter(prefix="/bookings", tags=["bookings"])


def _booking_out(db: Session, booking: Booking) -> BookingOut:
    customer = db.get(User, booking.user_id)
    worker = db.get(User, booking.worker_id)
    return BookingOut(
        id=booking.id,
        user_id=booking.user_id,
        worker_id=booking.worker_id,
        service=booking.service,
        scheduled_date=booking.scheduled_date,
        scheduled_time=booking.scheduled_time,
        address=booking.address,
        problem=booking.problem,
        status=booking.status,
        customer_name=customer.name if customer else None,
        worker_name=worker.name if worker else None,
        hourly_rate=booking.hourly_rate,
    )


@router.post("", response_model=BookingOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def create_booking(
    payload: BookingCreate,
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    row = db.execute(
        select(User, WorkerProfile)
        .join(WorkerProfile, WorkerProfile.user_id == User.id)
        .where(
            User.id == payload.worker_id,
            User.role == "worker",
            User.is_active.is_(True),
            WorkerProfile.approved.is_(True),
            WorkerProfile.available.is_(True),
        )
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Worker is unavailable")

    worker, profile = row
    booking = Booking(
        user_id=user.id,
        worker_id=worker.id,
        service=profile.service,
        scheduled_date=payload.scheduled_date,
        scheduled_time=payload.scheduled_time,
        hourly_rate=profile.hourly_rate,
        address=payload.address,
        problem=payload.problem,
        status="pending",
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return _booking_out(db, booking)


@router.get("", response_model=list[BookingOut])
def list_my_bookings(
    user: User = Depends(require_user),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    bookings = db.scalars(
        select(Booking)
        .where(Booking.user_id == user.id)
        .order_by(Booking.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [_booking_out(db, booking) for booking in bookings]


@router.get("/worker", response_model=list[BookingOut])
def list_worker_bookings(
    worker: User = Depends(require_worker),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    bookings = db.scalars(
        select(Booking)
        .where(Booking.worker_id == worker.id)
        .order_by(Booking.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [_booking_out(db, booking) for booking in bookings]


@router.patch("/{booking_id}/status", response_model=BookingOut, dependencies=[Depends(require_csrf)])
def update_booking_status(
    booking_id: str,
    payload: BookingStatusUpdate,
    worker: User = Depends(require_worker),
    db: Session = Depends(get_db),
):
    booking = db.scalar(
        select(Booking).where(Booking.id == booking_id, Booking.worker_id == worker.id)
    )
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    allowed = {"pending": "confirmed", "confirmed": "completed"}
    if allowed.get(booking.status) != payload.status:
        raise HTTPException(status_code=409, detail="This booking status change is not allowed")
    booking.status = payload.status
    db.commit()
    db.refresh(booking)
    return _booking_out(db, booking)


@router.post("/{booking_id}/cancel", response_model=BookingOut, dependencies=[Depends(require_csrf)])
def cancel_booking(
    booking_id: str,
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    booking = db.scalar(
        select(Booking).where(Booking.id == booking_id, Booking.user_id == user.id)
    )
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.status not in {"pending", "confirmed"}:
        raise HTTPException(status_code=409, detail="This booking can no longer be cancelled")
    booking.status = "cancelled"
    db.commit()
    db.refresh(booking)
    return _booking_out(db, booking)


@router.post("/{booking_id}/review", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def review_booking(
    booking_id: str,
    payload: ReviewCreate,
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    booking = db.scalar(
        select(Booking).where(Booking.id == booking_id, Booking.user_id == user.id)
    )
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.status != "completed":
        raise HTTPException(status_code=409, detail="Only completed bookings can be reviewed")
    if db.scalar(select(Review.id).where(Review.booking_id == booking.id)):
        raise HTTPException(status_code=409, detail="This booking already has a review")

    review = Review(
        booking_id=booking.id,
        user_id=user.id,
        worker_id=booking.worker_id,
        rating=payload.rating,
        text=payload.text.strip(),
    )
    db.add(review)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="This booking already has a review") from exc
    db.refresh(review)
    return ReviewOut(
        id=review.id,
        user_id=review.user_id,
        worker_id=review.worker_id,
        rating=review.rating,
        text=review.text,
        created_at=review.created_at,
    )
