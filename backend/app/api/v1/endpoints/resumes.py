from pathlib import Path
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.application import Application
from app.models.resume import Resume
from app.models.user import User, UserRole
from app.schemas.resume import ParsedResumeData, ResumeOut
from app.services.resume_service import (
    create_resume_from_upload,
    parse_uploaded_pdf_direct,
    process_resume_in_db,
    run_resume_pipeline_background,
)

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.post("/upload", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    sync: bool = Query(default=True, description="Process parsing immediately or in background"),
    current_user: User = Depends(require_roles(UserRole.CANDIDATE.value)),
    db: Session = Depends(get_db),
):
    resume = await create_resume_from_upload(db=db, candidate=current_user, upload=file)
    if sync:
        resume = process_resume_in_db(db=db, resume=resume)
    else:
        background_tasks.add_task(run_resume_pipeline_background, resume.id)
    return ResumeOut.model_validate(resume)


@router.post("/parse", response_model=ParsedResumeData)
async def parse_resume_preview(
    file: UploadFile = File(...),
    _: User = Depends(get_current_user),
):
    """Validate and parse a PDF resume into structured JSON without persisting it."""
    result = await parse_uploaded_pdf_direct(file)
    return ParsedResumeData.model_validate(result["parsed_data"])


@router.get("/me", response_model=list[ResumeOut])
def get_my_resumes(
    current_user: User = Depends(require_roles(UserRole.CANDIDATE.value)),
    db: Session = Depends(get_db),
):
    resumes = (
        db.query(Resume)
        .filter(Resume.candidate_id == current_user.id)
        .order_by(Resume.uploaded_at.desc())
        .all()
    )
    return [ResumeOut.model_validate(r) for r in resumes]


@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume(
    resume_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    if current_user.role == UserRole.CANDIDATE.value and resume.candidate_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this resume.")
    return ResumeOut.model_validate(resume)


@router.post("/{resume_id}/parse", response_model=ResumeOut)
@router.post("/{resume_id}/reparse", response_model=ResumeOut)
def parse_or_reparse_resume(
    resume_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    if current_user.role == UserRole.CANDIDATE.value and resume.candidate_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")

    resume = process_resume_in_db(db=db, resume=resume)
    return ResumeOut.model_validate(resume)


@router.patch("/{resume_id}/primary", response_model=ResumeOut)
def set_primary_resume(
    resume_id: uuid.UUID,
    current_user: User = Depends(require_roles(UserRole.CANDIDATE.value)),
    db: Session = Depends(get_db),
):
    resume = db.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    if resume.candidate_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")

    db.query(Resume).filter(Resume.candidate_id == current_user.id).update({"is_primary": False})
    resume.is_primary = True
    db.commit()
    db.refresh(resume)
    return ResumeOut.model_validate(resume)


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(
    resume_id: uuid.UUID,
    current_user: User = Depends(require_roles(UserRole.CANDIDATE.value)),
    db: Session = Depends(get_db),
):
    resume = db.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    if resume.candidate_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")

    in_use = db.query(Application).filter(Application.resume_id == resume.id).first()
    if in_use:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete a resume attached to an active job application.",
        )

    Path(resume.file_path).unlink(missing_ok=True)
    db.delete(resume)
    db.commit()
    return None
