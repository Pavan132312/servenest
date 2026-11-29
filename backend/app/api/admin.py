from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import require_admin, require_csrf
from app.models import User, WorkerProfile
from app.schemas import AdminUserOut

router = APIRouter(prefix="/admin", tags=["admin"])

@router.get("/workers/pending", response_model=list[AdminUserOut])
def pending_workers(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.scalars(select(User).join(WorkerProfile, WorkerProfile.user_id == User.id).where(WorkerProfile.approved.is_(False), User.role == "worker").order_by(User.created_at.asc()).limit(200)).all()

@router.post("/workers/{worker_id}/approve", dependencies=[Depends(require_csrf)])
def approve_worker(worker_id: str, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    profile = db.get(WorkerProfile, worker_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Worker profile not found")
    profile.approved = True
    db.commit()
    return {"approved": True}

@router.post("/workers/{worker_id}/suspend", dependencies=[Depends(require_csrf)])
def suspend_worker(worker_id: str, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    profile = db.get(WorkerProfile, worker_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Worker profile not found")
    profile.approved = False
    db.commit()
    return {"approved": False}
