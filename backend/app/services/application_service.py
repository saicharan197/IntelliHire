import uuid

from sqlalchemy.orm import Session, joinedload

from app.ai.ranker import build_job_embedding_text, build_resume_embedding_text, evaluate_candidate_match
from app.models.application import Application, ApplicationStageLog
from app.models.job import Job
from app.models.resume import ParsingStatus, Resume
from app.schemas.application import ApplicationOut, StageLogOut
from app.services.resume_service import process_resume_in_db


def score_application(db: Session, application: Application, job: Job, resume: Resume) -> Application:
    if resume.parsing_status != ParsingStatus.COMPLETED.value and resume.file_path:
        resume = process_resume_in_db(db, resume)

    job_text = build_job_embedding_text(
        title=job.title,
        department=job.department,
        description=job.description,
        required_skills=job.required_skills or [],
        preferred_skills=job.preferred_skills or [],
    )
    resume_text = build_resume_embedding_text(
        raw_text=resume.raw_text or "",
        extracted_skills=resume.extracted_skills or [],
    )

    result = evaluate_candidate_match(
        job_embedding=job.job_embedding,
        job_text_fallback=job_text,
        required_skills=job.required_skills or [],
        preferred_skills=job.preferred_skills or [],
        experience_min=job.experience_min,
        experience_max=job.experience_max,
        resume_embedding=resume.resume_embedding,
        resume_text_fallback=resume_text,
        candidate_skills=resume.extracted_skills or [],
        candidate_experience_years=resume.estimated_experience_years,
        candidate_education=(resume.parsed_data or {}).get("education", []),
        job_description=job.description,
    )

    application.ai_match_score = result.ai_match_score
    application.semantic_similarity_score = result.semantic_similarity_score
    application.skill_match_score = result.skill_match_score
    application.experience_score = result.experience_score
    application.education_score = result.education_score
    application.matched_skills = result.matched_skills
    application.missing_skills = result.missing_skills
    application.ai_summary = result.ai_summary
    return application


def recalculate_job_rankings(db: Session, job_id: uuid.UUID, rescore: bool = False) -> list[Application]:
    apps = (
        db.query(Application)
        .options(
            joinedload(Application.job),
            joinedload(Application.candidate),
            joinedload(Application.resume),
            joinedload(Application.stage_logs),
        )
        .filter(Application.job_id == job_id)
        .all()
    )

    if rescore:
        for app in apps:
            score_application(db, app, app.job, app.resume)

    apps.sort(key=lambda a: (-a.ai_match_score, -a.skill_match_score, a.applied_at))
    for idx, app in enumerate(apps, start=1):
        app.rank_position = idx

    db.commit()
    for app in apps:
        db.refresh(app)
    return apps


def serialize_application(app: Application) -> ApplicationOut:
    logs = sorted(app.stage_logs or [], key=lambda l: l.changed_at)
    return ApplicationOut(
        id=app.id,
        job_id=app.job_id,
        job_title=app.job.title if app.job else None,
        job_department=app.job.department if app.job else None,
        job_location=app.job.location if app.job else None,
        candidate_id=app.candidate_id,
        candidate_name=app.candidate.full_name if app.candidate else None,
        candidate_email=app.candidate.email if app.candidate else None,
        resume_id=app.resume_id,
        resume_file_name=app.resume.file_name if app.resume else None,
        extracted_skills=app.resume.extracted_skills if app.resume else [],
        estimated_experience_years=app.resume.estimated_experience_years if app.resume else 0.0,
        stage=app.stage,
        ai_match_score=app.ai_match_score,
        semantic_similarity_score=app.semantic_similarity_score,
        skill_match_score=app.skill_match_score,
        experience_score=app.experience_score,
        education_score=app.education_score,
        matched_skills=app.matched_skills or [],
        missing_skills=app.missing_skills or [],
        ai_summary=app.ai_summary,
        rank_position=app.rank_position,
        recruiter_notes=app.recruiter_notes,
        applied_at=app.applied_at,
        updated_at=app.updated_at,
        stage_logs=[StageLogOut.model_validate(log) for log in logs],
    )


def record_stage_change(
    db: Session,
    application: Application,
    changed_by_id: uuid.UUID,
    to_stage: str,
    note: str | None = None,
) -> None:
    from_stage = application.stage
    application.stage = to_stage
    log = ApplicationStageLog(
        application_id=application.id,
        changed_by=changed_by_id,
        from_stage=from_stage,
        to_stage=to_stage,
        note=note,
    )
    db.add(log)
