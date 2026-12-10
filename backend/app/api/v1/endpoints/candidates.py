import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import require_roles
from app.models.candidate_profile import CandidateProfile
from app.models.user import User, UserRole
from app.schemas.auth import CandidateProfileOut, CandidateProfileUpdate
from app.schemas.profiles import CandidateSummaryOut

router = APIRouter(prefix="/candidates", tags=["Candidates"])


def _serialize_candidate(user: User) -> CandidateSummaryOut:
    profile = user.candidate_profile
    resumes = user.resumes or []
    primary = next((r for r in resumes if r.is_primary), resumes[0] if resumes else None)
    return CandidateSummaryOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        phone=profile.phone if profile else None,
        location=profile.location if profile else None,
        headline=profile.headline if profile else None,
        total_experience_years=profile.total_experience_years if profile else 0.0,
        linkedin_url=profile.linkedin_url if profile else None,
        portfolio_url=profile.portfolio_url if profile else None,
        resume_count=len(resumes),
        primary_skills=primary.extracted_skills if primary else [],
    )


@router.get("", response_model=list[CandidateSummaryOut])
def list_candidates(
    q: str | None = Query(default=None),
    min_experience: float | None = Query(default=None, ge=0),
    _: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    candidates = (
        db.query(User)
        .options(joinedload(User.candidate_profile), joinedload(User.resumes))
        .filter(User.role == UserRole.CANDIDATE.value)
        .order_by(User.created_at.desc())
        .all()
    )
    items = [_serialize_candidate(c) for c in candidates]
    if min_experience is not None:
        items = [c for c in items if c.total_experience_years >= min_experience]
    if q:
        q_lower = q.lower().strip()
        items = [
            c
            for c in items
            if q_lower in c.full_name.lower()
            or q_lower in c.email.lower()
            or (c.headline and q_lower in c.headline.lower())
            or any(q_lower in s.lower() for s in c.primary_skills)
        ]
    return items


@router.get("/me", response_model=CandidateProfileOut)
def get_my_candidate_profile(
    current_user: User = Depends(require_roles(UserRole.CANDIDATE.value)),
    db: Session = Depends(get_db),
):
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if profile is None:
        profile = CandidateProfile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return CandidateProfileOut.model_validate(profile)


@router.put("/me", response_model=CandidateProfileOut)
def update_my_candidate_profile(
    payload: CandidateProfileUpdate,
    current_user: User = Depends(require_roles(UserRole.CANDIDATE.value)),
    db: Session = Depends(get_db),
):
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if profile is None:
        profile = CandidateProfile(user_id=current_user.id)
        db.add(profile)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)

    db.commit()
    db.refresh(profile)
    return CandidateProfileOut.model_validate(profile)


@router.get("/{candidate_id}", response_model=CandidateSummaryOut)
def get_candidate(
    candidate_id: uuid.UUID,
    _: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    user = (
        db.query(User)
        .options(joinedload(User.candidate_profile), joinedload(User.resumes))
        .filter(User.id == candidate_id, User.role == UserRole.CANDIDATE.value)
        .first()
    )
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found.")
    return _serialize_candidate(user)


@router.delete("/{candidate_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_candidate(
    candidate_id: uuid.UUID,
    _: User = Depends(require_roles(UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == candidate_id, User.role == UserRole.CANDIDATE.value).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found.")
    db.delete(user)
    db.commit()
    return None
