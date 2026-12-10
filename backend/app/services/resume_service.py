import logging
from pathlib import Path
import tempfile
import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.ai.pdf_extractor import InvalidPDFError, PDFExtractionError, ScannedPDFError
from app.ai.resume_parser import resume_parser_service
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models.candidate_profile import CandidateProfile
from app.models.resume import ParsingStatus, Resume
from app.models.user import User

logger = logging.getLogger(__name__)
settings = get_settings()


async def validate_pdf_upload(upload: UploadFile) -> tuple[str, bytes]:
    filename = upload.filename or "resume.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files (.pdf) are supported for resume upload.",
        )

    content = await upload.read()
    max_bytes = settings.MAX_RESUME_SIZE_MB * 1024 * 1024
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_RESUME_SIZE_MB} MB.",
        )
    if not content[:8].startswith(b"%PDF"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file header. Please upload a genuine PDF file.",
        )
    return Path(filename).name, content


async def create_resume_from_upload(
    db: Session,
    candidate: User,
    upload: UploadFile,
) -> Resume:
    clean_name, content = await validate_pdf_upload(upload)

    safe_name = f"{candidate.id}_{uuid.uuid4().hex}_{clean_name}"
    target_path = settings.upload_path / safe_name
    target_path.write_bytes(content)

    db.query(Resume).filter(Resume.candidate_id == candidate.id).update({"is_primary": False})

    resume = Resume(
        candidate_id=candidate.id,
        file_name=clean_name,
        file_path=str(target_path),
        file_size_bytes=len(content),
        parsing_status=ParsingStatus.PENDING.value,
        is_primary=True,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume


async def parse_uploaded_pdf_direct(upload: UploadFile) -> dict:
    clean_name, content = await validate_pdf_upload(upload)
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        bundle = resume_parser_service.parse_pdf(tmp_path)
        return {
            "file_name": clean_name,
            "page_count": bundle.page_count,
            "parsed_data": bundle.structured_data,
        }
    except ScannedPDFError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        )
    except (InvalidPDFError, PDFExtractionError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        )
    finally:
        tmp_path.unlink(missing_ok=True)


def process_resume_in_db(db: Session, resume: Resume) -> Resume:
    resume.parsing_status = ParsingStatus.PROCESSING.value
    resume.parsing_error = None
    db.commit()

    try:
        bundle = resume_parser_service.parse_pdf(resume.file_path)

        resume.raw_text = bundle.raw_text
        resume.parsed_data = bundle.structured_data
        resume.extracted_skills = bundle.extracted_skills
        resume.estimated_experience_years = bundle.estimated_experience_years
        resume.resume_embedding = bundle.embedding
        resume.parsing_status = ParsingStatus.COMPLETED.value

        profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == resume.candidate_id).first()
        if profile is not None:
            if profile.total_experience_years == 0 and bundle.estimated_experience_years > 0:
                profile.total_experience_years = bundle.estimated_experience_years
            if not profile.phone and bundle.structured_data.get("phone"):
                profile.phone = bundle.structured_data["phone"]

        db.commit()
        db.refresh(resume)
        return resume
    except ScannedPDFError as exc:
        # Never store fabricated candidate information for scanned/image-only PDFs
        resume.raw_text = None
        resume.parsed_data = None
        resume.extracted_skills = []
        resume.estimated_experience_years = 0.0
        resume.resume_embedding = None
        resume.parsing_status = ParsingStatus.SCANNED.value
        resume.parsing_error = str(exc)
        db.commit()
        db.refresh(resume)
        return resume
    except PDFExtractionError as exc:
        resume.raw_text = None
        resume.parsed_data = None
        resume.extracted_skills = []
        resume.estimated_experience_years = 0.0
        resume.resume_embedding = None
        resume.parsing_status = ParsingStatus.FAILED.value
        resume.parsing_error = str(exc)
        db.commit()
        db.refresh(resume)
        return resume
    except Exception as exc:
        logger.exception("Unexpected error parsing resume %s", resume.id)
        resume.parsing_status = ParsingStatus.FAILED.value
        resume.parsing_error = f"Parsing failed: {exc}"
        db.commit()
        db.refresh(resume)
        return resume


def run_resume_pipeline_background(resume_id: uuid.UUID) -> None:
    db = SessionLocal()
    try:
        resume = db.get(Resume, resume_id)
        if resume is not None:
            process_resume_in_db(db, resume)
    finally:
        db.close()
