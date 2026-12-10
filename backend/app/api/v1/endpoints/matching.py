import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.ai.ranker import build_job_embedding_text, build_resume_embedding_text, evaluate_candidate_match
from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.application import Application
from app.models.job import Job, JobStatus
from app.models.match_analysis import MatchAnalysis
from app.models.resume import ParsingStatus, Resume
from app.models.user import User, UserRole
from app.schemas.application import ApplicationOut
from app.schemas.matching import (
    CandidateRecommendationOut,
    JobRecommendationOut,
    MatchPreviewRequest,
    MatchPreviewResponse,
    MatchResultOut,
)
from app.services.application_service import recalculate_job_rankings, serialize_application

router = APIRouter(prefix="/matching", tags=["AI Matching"])


def _score_job_resume_pair(job: Job, resume: Resume):
    return evaluate_candidate_match(
        job_embedding=job.job_embedding,
        job_text_fallback=build_job_embedding_text(
            title=job.title,
            department=job.department,
            description=job.description,
            required_skills=job.required_skills or [],
            preferred_skills=job.preferred_skills or [],
        ),
        required_skills=job.required_skills or [],
        preferred_skills=job.preferred_skills or [],
        experience_min=job.experience_min,
        experience_max=job.experience_max,
        resume_embedding=resume.resume_embedding,
        resume_text_fallback=build_resume_embedding_text(
            raw_text=resume.raw_text or "",
            extracted_skills=resume.extracted_skills or [],
        ),
        candidate_skills=resume.extracted_skills or [],
        candidate_experience_years=resume.estimated_experience_years,
        candidate_education=(resume.parsed_data or {}).get("education", []),
        job_description=job.description,
    )


def _check_match_access(current_user: User, job: Job, resume: Resume) -> None:
    if current_user.role == UserRole.CANDIDATE.value and resume.candidate_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to score another candidate's resume.")
    if current_user.role == UserRole.RECRUITER.value and job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this job.")


def _save_match_result(db: Session, job: Job, resume: Resume, result) -> MatchAnalysis:
    analysis = (
        db.query(MatchAnalysis)
        .filter(MatchAnalysis.job_id == job.id, MatchAnalysis.resume_id == resume.id)
        .first()
    )
    if analysis is None:
        analysis = MatchAnalysis(job_id=job.id, resume_id=resume.id)
        db.add(analysis)

    analysis.ai_match_score = result.ai_match_score
    analysis.semantic_similarity_score = result.semantic_similarity_score
    analysis.skill_match_score = result.skill_match_score
    analysis.experience_score = result.experience_score
    analysis.education_score = result.education_score
    analysis.matched_skills = result.matched_skills
    analysis.missing_skills = result.missing_skills
    analysis.explanation = result.ai_summary
    db.commit()
    db.refresh(analysis)
    return analysis


@router.post("/score", response_model=MatchPreviewResponse)
def preview_match_score(
    payload: MatchPreviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.get(Job, payload.job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    resume = db.get(Resume, payload.resume_id)
    if resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    _check_match_access(current_user, job, resume)

    result = _score_job_resume_pair(job, resume)
    _save_match_result(db, job, resume, result)
    return MatchPreviewResponse(
        job_id=job.id,
        job_title=job.title,
        resume_id=resume.id,
        candidate_id=resume.candidate_id,
        ai_match_score=result.ai_match_score,
        semantic_similarity_score=result.semantic_similarity_score,
        skill_match_score=result.skill_match_score,
        experience_score=result.experience_score,
        education_score=result.education_score,
        matched_skills=result.matched_skills,
        missing_skills=result.missing_skills,
        ai_summary=result.ai_summary,
    )


@router.post("/analyze", response_model=MatchPreviewResponse)
def analyze_resume_against_job(
    payload: MatchPreviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return preview_match_score(payload, current_user, db)


@router.get("/results/{job_id}/{resume_id}", response_model=MatchResultOut)
def get_match_result(
    job_id: uuid.UUID,
    resume_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    resume = db.get(Resume, resume_id)
    if job is None or resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job or resume not found.")
    _check_match_access(current_user, job, resume)
    analysis = (
        db.query(MatchAnalysis)
        .filter(MatchAnalysis.job_id == job_id, MatchAnalysis.resume_id == resume_id)
        .first()
    )
    if analysis is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No matching result found. Analyze this resume first.")
    return analysis


@router.post("/jobs/{job_id}/rank", response_model=list[ApplicationOut])
def rank_applicants_for_job(
    job_id: uuid.UUID,
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    if current_user.role == UserRole.RECRUITER.value and job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this job.")

    ranked = recalculate_job_rankings(db, job_id, rescore=True)
    return [serialize_application(a) for a in ranked]


@router.get("/jobs/{job_id}/recommendations", response_model=list[CandidateRecommendationOut])
def recommend_candidates_for_job(
    job_id: uuid.UUID,
    limit: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    if current_user.role == UserRole.RECRUITER.value and job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this job.")

    applied_candidate_ids = {
        row[0]
        for row in db.query(Application.candidate_id).filter(Application.job_id == job_id).all()
    }
    resumes = (
        db.query(Resume)
        .options(joinedload(Resume.candidate))
        .filter(
            Resume.parsing_status == ParsingStatus.COMPLETED.value,
            Resume.is_primary.is_(True),
        )
        .all()
    )

    recommendations: list[CandidateRecommendationOut] = []
    for resume in resumes:
        if not resume.candidate or not resume.candidate.is_active:
            continue
        result = _score_job_resume_pair(job, resume)
        recommendations.append(
            CandidateRecommendationOut(
                candidate_id=resume.candidate_id,
                candidate_name=resume.candidate.full_name,
                candidate_email=resume.candidate.email,
                resume_id=resume.id,
                resume_file_name=resume.file_name,
                estimated_experience_years=resume.estimated_experience_years,
                ai_match_score=result.ai_match_score,
                semantic_similarity_score=result.semantic_similarity_score,
                skill_match_score=result.skill_match_score,
                experience_score=result.experience_score,
                education_score=result.education_score,
                matched_skills=result.matched_skills,
                missing_skills=result.missing_skills,
                ai_summary=result.ai_summary,
                already_applied=resume.candidate_id in applied_candidate_ids,
            )
        )

    recommendations.sort(key=lambda r: (-r.ai_match_score, -r.skill_match_score))
    return recommendations[:limit]


@router.get("/candidates/me/recommended-jobs", response_model=list[JobRecommendationOut])
def recommend_jobs_for_candidate(
    limit: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(require_roles(UserRole.CANDIDATE.value)),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(
            Resume.candidate_id == current_user.id,
            Resume.parsing_status == ParsingStatus.COMPLETED.value,
        )
        .order_by(Resume.is_primary.desc(), Resume.uploaded_at.desc())
        .first()
    )
    if resume is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Upload and parse a PDF resume first to receive AI job recommendations.",
        )

    applied_job_ids = {
        row[0]
        for row in db.query(Application.job_id).filter(Application.candidate_id == current_user.id).all()
    }
    open_jobs = db.query(Job).filter(Job.status == JobStatus.OPEN.value).all()

    recs: list[JobRecommendationOut] = []
    for job in open_jobs:
        result = _score_job_resume_pair(job, resume)
        recs.append(
            JobRecommendationOut(
                job_id=job.id,
                title=job.title,
                department=job.department,
                location=job.location,
                salary_range=job.salary_range,
                ai_match_score=result.ai_match_score,
                semantic_similarity_score=result.semantic_similarity_score,
                skill_match_score=result.skill_match_score,
                experience_score=result.experience_score,
                education_score=result.education_score,
                matched_skills=result.matched_skills,
                missing_skills=result.missing_skills,
                ai_summary=result.ai_summary,
                already_applied=job.id in applied_job_ids,
            )
        )

    recs.sort(key=lambda r: (-r.ai_match_score, -r.skill_match_score))
    return recs[:limit]
