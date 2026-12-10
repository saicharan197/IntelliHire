import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.ai.embedder import compute_embedding
from app.ai.nlp_parser import normalize_skill
from app.ai.ranker import build_job_embedding_text
from app.core.database import get_db
from app.core.security import get_optional_user, require_roles
from app.models.job import Job, JobStatus
from app.models.user import User, UserRole
from app.schemas.job import JobCreate, JobOut, JobStatusUpdate, JobUpdate
from app.services.application_service import recalculate_job_rankings

router = APIRouter(prefix="/jobs", tags=["Jobs"])


def _serialize_job(job: Job) -> JobOut:
    return JobOut(
        id=job.id,
        recruiter_id=job.recruiter_id,
        recruiter_name=job.recruiter.full_name if job.recruiter else None,
        title=job.title,
        department=job.department,
        location=job.location,
        employment_type=job.employment_type,
        experience_min=job.experience_min,
        experience_max=job.experience_max,
        salary_range=job.salary_range,
        description=job.description,
        required_skills=job.required_skills or [],
        preferred_skills=job.preferred_skills or [],
        status=job.status,
        applicant_count=len(job.applications) if job.applications is not None else 0,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


def _normalize_skills_list(skills: list[str]) -> list[str]:
    seen: list[str] = []
    for s in skills:
        norm = normalize_skill(s)
        if norm and norm not in seen:
            seen.append(norm)
    return seen


def _ensure_job_access(job: Job, user: User) -> None:
    if user.role == UserRole.ADMIN.value:
        return
    if user.role == UserRole.RECRUITER.value and job.recruiter_id == user.id:
        return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to modify this job.")


@router.get("", response_model=list[JobOut])
def list_jobs(
    q: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    employment_type: str | None = Query(default=None),
    mine_only: bool = Query(default=False),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Job)
        .options(joinedload(Job.recruiter), joinedload(Job.applications))
        .order_by(Job.created_at.desc())
    )

    if current_user is None or current_user.role == UserRole.CANDIDATE.value:
        query = query.filter(Job.status == JobStatus.OPEN.value)
    else:
        if mine_only and current_user.role == UserRole.RECRUITER.value:
            query = query.filter(Job.recruiter_id == current_user.id)
        if status_filter:
            query = query.filter(Job.status == status_filter)

    if employment_type:
        query = query.filter(Job.employment_type == employment_type)

    jobs = query.all()
    if q:
        q_lower = q.lower().strip()
        jobs = [
            j
            for j in jobs
            if q_lower in j.title.lower()
            or q_lower in j.department.lower()
            or q_lower in j.location.lower()
            or any(q_lower in s.lower() for s in (j.required_skills or []))
        ]

    return [_serialize_job(job) for job in jobs]


@router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreate,
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    req_skills = _normalize_skills_list(payload.required_skills)
    pref_skills = _normalize_skills_list(payload.preferred_skills)

    embed_text = build_job_embedding_text(
        title=payload.title,
        department=payload.department,
        description=payload.description,
        required_skills=req_skills,
        preferred_skills=pref_skills,
    )
    embedding = compute_embedding(embed_text)

    job = Job(
        recruiter_id=current_user.id,
        title=payload.title.strip(),
        department=payload.department.strip(),
        location=payload.location.strip(),
        employment_type=payload.employment_type,
        experience_min=payload.experience_min,
        experience_max=max(payload.experience_min, payload.experience_max),
        salary_range=payload.salary_range,
        description=payload.description.strip(),
        required_skills=req_skills,
        preferred_skills=pref_skills,
        status=payload.status,
        job_embedding=embedding,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    job = (
        db.query(Job)
        .options(joinedload(Job.recruiter), joinedload(Job.applications))
        .filter(Job.id == job.id)
        .first()
    )
    return _serialize_job(job)


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: uuid.UUID, db: Session = Depends(get_db)):
    job = (
        db.query(Job)
        .options(joinedload(Job.recruiter), joinedload(Job.applications))
        .filter(Job.id == job_id)
        .first()
    )
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    return _serialize_job(job)


@router.put("/{job_id}", response_model=JobOut)
def update_job(
    job_id: uuid.UUID,
    payload: JobUpdate,
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    job = (
        db.query(Job)
        .options(joinedload(Job.recruiter), joinedload(Job.applications))
        .filter(Job.id == job_id)
        .first()
    )
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    _ensure_job_access(job, current_user)

    updates = payload.model_dump(exclude_unset=True)
    if "required_skills" in updates and updates["required_skills"] is not None:
        updates["required_skills"] = _normalize_skills_list(updates["required_skills"])
    if "preferred_skills" in updates and updates["preferred_skills"] is not None:
        updates["preferred_skills"] = _normalize_skills_list(updates["preferred_skills"])

    for field, val in updates.items():
        setattr(job, field, val)

    recompute = any(k in updates for k in {"title", "department", "description", "required_skills", "preferred_skills"})
    if recompute:
        embed_text = build_job_embedding_text(
            title=job.title,
            department=job.department,
            description=job.description,
            required_skills=job.required_skills or [],
            preferred_skills=job.preferred_skills or [],
        )
        job.job_embedding = compute_embedding(embed_text)

    db.commit()
    if recompute and job.applications:
        recalculate_job_rankings(db, job.id, rescore=True)
    db.refresh(job)
    return _serialize_job(job)


@router.patch("/{job_id}/status", response_model=JobOut)
def update_job_status(
    job_id: uuid.UUID,
    payload: JobStatusUpdate,
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    job = (
        db.query(Job)
        .options(joinedload(Job.recruiter), joinedload(Job.applications))
        .filter(Job.id == job_id)
        .first()
    )
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    _ensure_job_access(job, current_user)

    job.status = payload.status
    db.commit()
    db.refresh(job)
    return _serialize_job(job)


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(
    job_id: uuid.UUID,
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    _ensure_job_access(job, current_user)

    db.delete(job)
    db.commit()
    return None
