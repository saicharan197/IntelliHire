import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.application import Application, ApplicationStage
from app.models.interview import Interview
from app.models.job import Job
from app.models.user import User, UserRole
from app.schemas.interview import InterviewCreate, InterviewOut, InterviewUpdate
from app.services.application_service import record_stage_change

router = APIRouter(prefix="/interviews", tags=["Interviews"])


def _serialize_interview(interview: Interview) -> InterviewOut:
    app = interview.application
    return InterviewOut(
        id=interview.id,
        application_id=interview.application_id,
        scheduled_by=interview.scheduled_by,
        job_title=app.job.title if app and app.job else None,
        candidate_name=app.candidate.full_name if app and app.candidate else None,
        candidate_email=app.candidate.email if app and app.candidate else None,
        interviewer_name=interview.interviewer_name,
        scheduled_at=interview.scheduled_at,
        duration_minutes=interview.duration_minutes,
        interview_type=interview.interview_type,
        meeting_link=interview.meeting_link,
        status=interview.status,
        feedback=interview.feedback,
        rating=interview.rating,
        created_at=interview.created_at,
    )


@router.get("", response_model=list[InterviewOut])
def list_interviews(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Interview)
        .join(Application, Interview.application_id == Application.id)
        .join(Job, Application.job_id == Job.id)
        .options(
            joinedload(Interview.application).joinedload(Application.job),
            joinedload(Interview.application).joinedload(Application.candidate),
        )
        .order_by(Interview.scheduled_at.asc())
    )

    if current_user.role == UserRole.CANDIDATE.value:
        query = query.filter(Application.candidate_id == current_user.id)
    elif current_user.role == UserRole.RECRUITER.value:
        query = query.filter(Job.recruiter_id == current_user.id)

    return [_serialize_interview(i) for i in query.all()]


@router.post("", response_model=InterviewOut, status_code=status.HTTP_201_CREATED)
def schedule_interview(
    payload: InterviewCreate,
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    app = (
        db.query(Application)
        .options(joinedload(Application.job), joinedload(Application.candidate))
        .filter(Application.id == payload.application_id)
        .first()
    )
    if app is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    if current_user.role == UserRole.RECRUITER.value and app.job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")

    interview = Interview(
        application_id=app.id,
        scheduled_by=current_user.id,
        interviewer_name=payload.interviewer_name.strip(),
        scheduled_at=payload.scheduled_at,
        duration_minutes=payload.duration_minutes,
        interview_type=payload.interview_type,
        meeting_link=payload.meeting_link,
    )
    db.add(interview)

    if app.stage in {
        ApplicationStage.APPLIED.value,
        ApplicationStage.SCREENING.value,
        ApplicationStage.SHORTLISTED.value,
    }:
        record_stage_change(
            db=db,
            application=app,
            changed_by_id=current_user.id,
            to_stage=ApplicationStage.INTERVIEW.value,
            note=f"Scheduled {payload.interview_type} interview",
        )

    db.commit()
    loaded = (
        db.query(Interview)
        .options(
            joinedload(Interview.application).joinedload(Application.job),
            joinedload(Interview.application).joinedload(Application.candidate),
        )
        .filter(Interview.id == interview.id)
        .first()
    )
    return _serialize_interview(loaded)


@router.patch("/{interview_id}", response_model=InterviewOut)
def update_interview(
    interview_id: uuid.UUID,
    payload: InterviewUpdate,
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    interview = (
        db.query(Interview)
        .options(
            joinedload(Interview.application).joinedload(Application.job),
            joinedload(Interview.application).joinedload(Application.candidate),
        )
        .filter(Interview.id == interview_id)
        .first()
    )
    if interview is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found.")
    if current_user.role == UserRole.RECRUITER.value and interview.application.job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(interview, field, value)

    db.commit()
    db.refresh(interview)
    return _serialize_interview(interview)


@router.get("/{interview_id}", response_model=InterviewOut)
def get_interview(
    interview_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = (
        db.query(Interview)
        .options(
            joinedload(Interview.application).joinedload(Application.job),
            joinedload(Interview.application).joinedload(Application.candidate),
        )
        .filter(Interview.id == interview_id)
        .first()
    )
    if interview is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found.")
    if current_user.role == UserRole.CANDIDATE.value and interview.application.candidate_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")
    if current_user.role == UserRole.RECRUITER.value and interview.application.job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")
    return _serialize_interview(interview)


@router.delete("/{interview_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_interview(
    interview_id: uuid.UUID,
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    interview = (
        db.query(Interview)
        .options(joinedload(Interview.application).joinedload(Application.job))
        .filter(Interview.id == interview_id)
        .first()
    )
    if interview is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found.")
    if current_user.role == UserRole.RECRUITER.value and interview.application.job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")
    db.delete(interview)
    db.commit()
    return None
