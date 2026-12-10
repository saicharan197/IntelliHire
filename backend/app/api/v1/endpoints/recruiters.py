import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import require_roles
from app.models.recruiter_profile import RecruiterProfile
from app.models.user import User, UserRole
from app.schemas.profiles import RecruiterProfileOut, RecruiterProfileUpdate, RecruiterSummaryOut

router = APIRouter(prefix="/recruiters", tags=["Recruiters"])


def _serialize_recruiter(user: User) -> RecruiterSummaryOut:
    profile = user.recruiter_profile
    return RecruiterSummaryOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        company_name=profile.company_name if profile else "IntelliHire Talent Team",
        department=profile.department if profile else "Talent Acquisition",
        job_title=profile.job_title if profile else "Technical Recruiter",
        phone=profile.phone if profile else None,
        linkedin_url=profile.linkedin_url if profile else None,
        bio=profile.bio if profile else None,
        jobs_posted_count=len(user.posted_jobs) if user.posted_jobs is not None else 0,
    )


@router.get("", response_model=list[RecruiterSummaryOut])
def list_recruiters(
    _: User = Depends(require_roles(UserRole.ADMIN.value, UserRole.RECRUITER.value)),
    db: Session = Depends(get_db),
):
    recruiters = (
        db.query(User)
        .options(joinedload(User.recruiter_profile), joinedload(User.posted_jobs))
        .filter(User.role == UserRole.RECRUITER.value)
        .order_by(User.created_at.desc())
        .all()
    )
    return [_serialize_recruiter(r) for r in recruiters]


@router.get("/me", response_model=RecruiterProfileOut)
def get_my_recruiter_profile(
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    profile = db.query(RecruiterProfile).filter(RecruiterProfile.user_id == current_user.id).first()
    if profile is None:
        profile = RecruiterProfile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return RecruiterProfileOut.model_validate(profile)


@router.put("/me", response_model=RecruiterProfileOut)
def update_my_recruiter_profile(
    payload: RecruiterProfileUpdate,
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    profile = db.query(RecruiterProfile).filter(RecruiterProfile.user_id == current_user.id).first()
    if profile is None:
        profile = RecruiterProfile(user_id=current_user.id)
        db.add(profile)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)

    db.commit()
    db.refresh(profile)
    return RecruiterProfileOut.model_validate(profile)


@router.get("/{recruiter_id}", response_model=RecruiterSummaryOut)
def get_recruiter(
    recruiter_id: uuid.UUID,
    _: User = Depends(require_roles(UserRole.ADMIN.value, UserRole.RECRUITER.value)),
    db: Session = Depends(get_db),
):
    user = (
        db.query(User)
        .options(joinedload(User.recruiter_profile), joinedload(User.posted_jobs))
        .filter(User.id == recruiter_id, User.role == UserRole.RECRUITER.value)
        .first()
    )
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recruiter not found.")
    return _serialize_recruiter(user)
