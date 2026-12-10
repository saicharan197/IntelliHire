import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.application import Application, ApplicationStage, ApplicationStageLog
from app.models.job import Job, JobStatus
from app.models.resume import Resume
from app.models.user import User, UserRole
from app.schemas.application import ApplicationCreate, ApplicationOut, ApplicationStageUpdate
from app.services.application_service import (
    recalculate_job_rankings,
    record_stage_change,
    score_application,
    serialize_application,
)

router = APIRouter(tags=["Applications & Matching"])


def _load_application(db: Session, app_id: uuid.UUID) -> Application | None:
    return (
        db.query(Application)
        .options(
            joinedload(Application.job),
            joinedload(Application.candidate),
            joinedload(Application.resume),
            joinedload(Application.stage_logs),
        )
        .filter(Application.id == app_id)
        .first()
    )


def _ensure_recruiter_job_access(job: Job, user: User) -> None:
    if user.role == UserRole.ADMIN.value:
        return
    if user.role == UserRole.RECRUITER.value and job.recruiter_id == user.id:
        return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this job's applicants.")


@router.post("/applications", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
def apply_to_job(
    payload: ApplicationCreate,
    current_user: User = Depends(require_roles(UserRole.CANDIDATE.value)),
    db: Session = Depends(get_db),
):
    job = db.get(Job, payload.job_id)
    if job is None or job.status != JobStatus.OPEN.value:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Open job not found.")

    resume = db.get(Resume, payload.resume_id)
    if resume is None or resume.candidate_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found for candidate.")

    existing = (
        db.query(Application)
        .filter(Application.job_id == job.id, Application.candidate_id == current_user.id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="You have already applied to this job.")

    app = Application(
        job_id=job.id,
        candidate_id=current_user.id,
        resume_id=resume.id,
        stage=ApplicationStage.APPLIED.value,
    )
    score_application(db, app, job, resume)
    db.add(app)
    db.flush()

    db.add(
        ApplicationStageLog(
            application_id=app.id,
            changed_by=current_user.id,
            from_stage=None,
            to_stage=ApplicationStage.APPLIED.value,
            note="Candidate submitted application",
        )
    )
    db.commit()

    recalculate_job_rankings(db, job.id, rescore=False)
    loaded = _load_application(db, app.id)
    return serialize_application(loaded)


@router.get("/applications/me", response_model=list[ApplicationOut])
def get_my_applications(
    current_user: User = Depends(require_roles(UserRole.CANDIDATE.value)),
    db: Session = Depends(get_db),
):
    apps = (
        db.query(Application)
        .options(
            joinedload(Application.job),
            joinedload(Application.candidate),
            joinedload(Application.resume),
            joinedload(Application.stage_logs),
        )
        .filter(Application.candidate_id == current_user.id)
        .order_by(Application.applied_at.desc())
        .all()
    )
    return [serialize_application(a) for a in apps]


@router.get("/jobs/{job_id}/applications", response_model=list[ApplicationOut])
def get_job_applications(
    job_id: uuid.UUID,
    stage: str | None = Query(default=None),
    min_score: float | None = Query(default=None, ge=0, le=100),
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    _ensure_recruiter_job_access(job, current_user)

    query = (
        db.query(Application)
        .options(
            joinedload(Application.job),
            joinedload(Application.candidate),
            joinedload(Application.resume),
            joinedload(Application.stage_logs),
        )
        .filter(Application.job_id == job_id)
        .order_by(Application.ai_match_score.desc(), Application.applied_at.asc())
    )
    if stage:
        query = query.filter(Application.stage == stage)
    if min_score is not None:
        query = query.filter(Application.ai_match_score >= min_score)

    return [serialize_application(a) for a in query.all()]


@router.post("/jobs/{job_id}/rank", response_model=list[ApplicationOut])
def rank_job_candidates(
    job_id: uuid.UUID,
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    _ensure_recruiter_job_access(job, current_user)

    ranked = recalculate_job_rankings(db, job_id, rescore=True)
    return [serialize_application(a) for a in ranked]


@router.get("/applications/{app_id}", response_model=ApplicationOut)
def get_application_detail(
    app_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app = _load_application(db, app_id)
    if app is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")

    if current_user.role == UserRole.CANDIDATE.value and app.candidate_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")
    if current_user.role == UserRole.RECRUITER.value and app.job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")

    return serialize_application(app)


@router.patch("/applications/{app_id}/stage", response_model=ApplicationOut)
def update_application_stage(
    app_id: uuid.UUID,
    payload: ApplicationStageUpdate,
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    app = _load_application(db, app_id)
    if app is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    _ensure_recruiter_job_access(app.job, current_user)

    if payload.recruiter_notes is not None:
        app.recruiter_notes = payload.recruiter_notes

    if app.stage != payload.stage:
        record_stage_change(
            db=db,
            application=app,
            changed_by_id=current_user.id,
            to_stage=payload.stage,
            note=payload.note,
        )

    db.commit()
    loaded = _load_application(db, app.id)
    return serialize_application(loaded)


@router.delete("/applications/{app_id}", status_code=status.HTTP_204_NO_CONTENT)
def withdraw_or_delete_application(
    app_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app = _load_application(db, app_id)
    if app is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")

    if current_user.role == UserRole.CANDIDATE.value:
        if app.candidate_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")
        if app.stage not in {ApplicationStage.APPLIED.value, ApplicationStage.SCREENING.value}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot withdraw application after shortlisting or interview stages.",
            )
    elif current_user.role == UserRole.RECRUITER.value and app.job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")

    job_id = app.job_id
    db.delete(app)
    db.commit()
    recalculate_job_rankings(db, job_id, rescore=False)
    return None
