from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import require_csrf, require_user, require_worker
from app.models import Job, JobApplication, User, WorkerProfile
from app.schemas import JobApplicationCreate, JobApplicationOut, JobCreate, JobOut

router = APIRouter(prefix="/jobs", tags=["jobs"])


def _job_out(db: Session, job: Job, *, include_address: bool) -> JobOut:
    count = db.scalar(
        select(func.count(JobApplication.id)).where(JobApplication.job_id == job.id)
    ) or 0
    return JobOut(
        id=job.id,
        title=job.title,
        service=job.service,
        description=job.description,
        city=job.city,
        budget=job.budget,
        requested_date=job.requested_date,
        requested_time=job.requested_time,
        status=job.status,
        applicant_count=int(count),
        address=job.address if include_address else None,
    )


@router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def post_job(
    payload: JobCreate,
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    job = Job(user_id=user.id, **payload.model_dump(), status="open")
    db.add(job)
    db.commit()
    db.refresh(job)
    return _job_out(db, job, include_address=True)


@router.get("/mine", response_model=list[JobOut])
def list_my_jobs(
    user: User = Depends(require_user),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    jobs = db.scalars(
        select(Job)
        .where(Job.user_id == user.id)
        .order_by(Job.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [_job_out(db, job, include_address=True) for job in jobs]


@router.get("/worker-feed", response_model=list[JobOut])
def worker_job_feed(
    worker: User = Depends(require_worker),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    profile = db.get(WorkerProfile, worker.id)
    if not profile or not profile.approved:
        return []
    jobs = db.scalars(
        select(Job)
        .where(
            Job.status == "open",
            Job.service == profile.service,
            func.lower(Job.city) == (worker.city or "").lower(),
        )
        .order_by(Job.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [_job_out(db, job, include_address=False) for job in jobs]


@router.post("/{job_id}/applications", response_model=JobApplicationOut, dependencies=[Depends(require_csrf)])
def apply_to_job(
    job_id: str,
    payload: JobApplicationCreate,
    worker: User = Depends(require_worker),
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    profile = db.get(WorkerProfile, worker.id)
    if not job or job.status != "open" or not profile or not profile.approved:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.user_id == worker.id:
        raise HTTPException(status_code=403, detail="You cannot apply to your own job")
    if job.service != profile.service or job.city.lower() != (worker.city or "").lower():
        raise HTTPException(status_code=403, detail="This job does not match your profile")

    application = JobApplication(job_id=job.id, worker_id=worker.id, message=payload.message.strip())
    db.add(application)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="You have already applied to this job") from exc
    return JobApplicationOut(
        id=application.id,
        job_id=job.id,
        worker_id=worker.id,
        worker_name=worker.name,
        service=profile.service,
        city=worker.city or "",
        experience=profile.experience,
        message=application.message,
        status=application.status,
    )


@router.get("/{job_id}/applications", response_model=list[JobApplicationOut])
def list_applicants(
    job_id: str,
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    job = db.scalar(select(Job).where(Job.id == job_id, Job.user_id == user.id))
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    rows = db.execute(
        select(JobApplication, User, WorkerProfile)
        .join(User, User.id == JobApplication.worker_id)
        .join(WorkerProfile, WorkerProfile.user_id == User.id)
        .where(JobApplication.job_id == job.id)
        .order_by(JobApplication.created_at.asc())
    ).all()
    return [
        JobApplicationOut(
            id=application.id,
            job_id=job.id,
            worker_id=worker.id,
            worker_name=worker.name,
            service=profile.service,
            city=worker.city or "",
            experience=profile.experience,
            message=application.message,
            status=application.status,
        )
        for application, worker, profile in rows
    ]
