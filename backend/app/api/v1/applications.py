from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.redis_client import invalidate_user_cache
from app.core.security import get_current_user
from app.models.models import Application, Job, JobMatch, Resume, User
from app.schemas.schemas import ApplicationCreate, ApplicationOut, ApplicationPatch
from app.services.helpers import log_activity

router = APIRouter(prefix="/applications", tags=["Application Tracker"])

VALID_STATUSES = {"Saved", "Applied", "Interview", "Rejected"}


def _serialize_app(db: Session, app: Application) -> ApplicationOut:
    match = (
        db.query(JobMatch)
        .filter(JobMatch.profile_id == app.profile_id, JobMatch.job_id == app.job_id)
        .first()
    )
    return ApplicationOut(
        id=app.id,
        job_id=app.job_id,
        job_title=app.job.title,
        company=app.job.company,
        location=app.job.location,
        work_mode=app.job.work_mode,
        job_type=app.job.job_type,
        resume_id=app.resume_id,
        status=app.status,
        notes=app.notes or "",
        applied_date=app.applied_date or "",
        original_url=app.original_url or app.job.original_url,
        match_score=match.overall_score if match else None,
        updated_at=app.updated_at,
    )


@router.get("", response_model=List[ApplicationOut])
def list_applications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.profile:
        return []
    apps = (
        db.query(Application)
        .filter(Application.profile_id == current_user.profile.id)
        .order_by(Application.updated_at.desc())
        .all()
    )
    return [_serialize_app(db, a) for a in apps]


@router.post("", response_model=ApplicationOut, status_code=201)
def create_or_save_application(
    payload: ApplicationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = current_user.profile
    if not profile:
        raise HTTPException(status_code=400, detail="Candidate profile not found.")
    if payload.status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail=f"Status must be one of {sorted(VALID_STATUSES)}")

    job = db.query(Job).filter(Job.id == payload.job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    if payload.resume_id is not None:
        owned_resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.profile_id == profile.id).first()
        if not owned_resume:
            raise HTTPException(status_code=404, detail="Referenced resume not found.")

    existing = (
        db.query(Application)
        .filter(Application.profile_id == profile.id, Application.job_id == job.id)
        .first()
    )
    if existing:
        existing.status = payload.status
        if payload.notes:
            existing.notes = payload.notes
        if payload.applied_date:
            existing.applied_date = payload.applied_date
        if payload.resume_id is not None:
            existing.resume_id = payload.resume_id
        app = existing
    else:
        app = Application(
            profile_id=profile.id,
            job_id=job.id,
            resume_id=payload.resume_id,
            status=payload.status,
            notes=payload.notes,
            applied_date=payload.applied_date,
            original_url=payload.original_url or job.original_url,
        )
        db.add(app)

    log_activity(db, profile.id, f"Job {payload.status}", f"{job.title} at {job.company}")
    db.commit()
    db.refresh(app)
    invalidate_user_cache(current_user.id, profile.id)
    return _serialize_app(db, app)


@router.patch("/{application_id}", response_model=ApplicationOut)
def update_application(
    application_id: int,
    payload: ApplicationPatch,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = current_user.profile
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found.")
    app = (
        db.query(Application)
        .filter(Application.id == application_id, Application.profile_id == profile.id)
        .first()
    )
    if not app:
        raise HTTPException(status_code=404, detail="Application not found.")

    if payload.status is not None:
        if payload.status not in VALID_STATUSES:
            raise HTTPException(status_code=400, detail=f"Status must be one of {sorted(VALID_STATUSES)}")
        app.status = payload.status
    if payload.notes is not None:
        app.notes = payload.notes
    if payload.applied_date is not None:
        app.applied_date = payload.applied_date
    if payload.resume_id is not None:
        owned_resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.profile_id == profile.id).first()
        if not owned_resume:
            raise HTTPException(status_code=404, detail="Referenced resume not found.")
        app.resume_id = payload.resume_id

    log_activity(db, profile.id, f"Application -> {app.status}", f"{app.job.title} at {app.job.company}")
    db.commit()
    db.refresh(app)
    invalidate_user_cache(current_user.id, profile.id)
    return _serialize_app(db, app)


@router.delete("/by-job/{job_id}", status_code=204)
def unsave_job_application(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.profile:
        raise HTTPException(status_code=404, detail="Profile not found.")
    app = (
        db.query(Application)
        .filter(Application.job_id == job_id, Application.profile_id == current_user.profile.id)
        .first()
    )
    if not app:
        raise HTTPException(status_code=404, detail="Saved job not found.")
    job_title = app.job.title if app.job else f"Job #{job_id}"
    company = app.job.company if app.job else ""
    db.delete(app)
    log_activity(db, current_user.profile.id, "Job Unsaved", f"{job_title} at {company}".strip())
    db.commit()
    invalidate_user_cache(current_user.id, current_user.profile.id)


@router.delete("/{application_id}", status_code=204)
def delete_application(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.profile:
        raise HTTPException(status_code=404, detail="Profile not found.")
    app = (
        db.query(Application)
        .filter(Application.id == application_id, Application.profile_id == current_user.profile.id)
        .first()
    )
    if not app:
        raise HTTPException(status_code=404, detail="Application not found.")
    db.delete(app)
    db.commit()
    invalidate_user_cache(current_user.id, current_user.profile.id)
