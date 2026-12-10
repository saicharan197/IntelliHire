from datetime import datetime, timedelta, timezone
from pathlib import Path
import logging

import pymupdf
from sqlalchemy.orm import Session

from app.ai.embedder import compute_embedding
from app.ai.ranker import build_job_embedding_text
from app.core.config import get_settings
from app.core.security import hash_password
from app.models.application import Application, ApplicationStage, ApplicationStageLog
from app.models.candidate_profile import CandidateProfile
from app.models.interview import Interview, InterviewStatus, InterviewType
from app.models.job import EmploymentType, Job, JobStatus
from app.models.recruiter_profile import RecruiterProfile
from app.models.resume import Resume
from app.models.user import User, UserRole
from app.services.application_service import recalculate_job_rankings, score_application
from app.services.resume_service import process_resume_in_db

logger = logging.getLogger(__name__)
settings = get_settings()


def _create_sample_pdf(path: Path, lines: list[str]) -> int:
    doc = pymupdf.open()
    page = doc.new_page()
    y = 60
    for line in lines:
        page.insert_text((50, y), line, fontsize=11)
        y += 18
    doc.save(str(path))
    doc.close()
    return path.stat().st_size


def seed_demo_data(db: Session) -> None:
    if db.query(User).count() > 0:
        return

    admin_pw = settings.SEED_ADMIN_PASSWORD
    recruiter_pw = settings.SEED_RECRUITER_PASSWORD
    candidate_pw = settings.SEED_CANDIDATE_PASSWORD
    if not (admin_pw and recruiter_pw and candidate_pw):
        logger.info("Skipping demo user seed: SEED_*_PASSWORD environment variables not set.")
        return

    logger.info("Seeding IntelliHire demo data...")

    admin = User(
        email="admin@intellihire.ai",
        password_hash=hash_password(admin_pw),
        full_name="Elena Vance",
        role=UserRole.ADMIN.value,
    )
    recruiter = User(
        email="recruiter@intellihire.ai",
        password_hash=hash_password(recruiter_pw),
        full_name="Jordan Blake",
        role=UserRole.RECRUITER.value,
    )
    cand1 = User(
        email="alex.chen@example.com",
        password_hash=hash_password(candidate_pw),
        full_name="Alex Chen",
        role=UserRole.CANDIDATE.value,
    )
    cand2 = User(
        email="priya.nair@example.com",
        password_hash=hash_password(candidate_pw),
        full_name="Priya Nair",
        role=UserRole.CANDIDATE.value,
    )
    cand3 = User(
        email="marcus.reed@example.com",
        password_hash=hash_password(candidate_pw),
        full_name="Marcus Reed",
        role=UserRole.CANDIDATE.value,
    )
    db.add_all([admin, recruiter, cand1, cand2, cand3])
    db.flush()

    db.add(
        RecruiterProfile(
            user_id=recruiter.id,
            company_name="IntelliHire Talent Labs",
            department="Engineering Recruiting",
            job_title="Lead Technical Recruiter",
        )
    )

    db.add_all(
        [
            CandidateProfile(
                user_id=cand1.id,
                phone="+1-555-0142",
                location="San Francisco, CA",
                headline="Senior Python & FastAPI Backend Engineer",
                total_experience_years=5.0,
                linkedin_url="https://linkedin.com/in/alexchen-dev",
            ),
            CandidateProfile(
                user_id=cand2.id,
                phone="+1-555-0188",
                location="Austin, TX",
                headline="Applied ML & NLP Engineer",
                total_experience_years=4.0,
                linkedin_url="https://linkedin.com/in/priyanair-ai",
            ),
            CandidateProfile(
                user_id=cand3.id,
                phone="+1-555-0194",
                location="New York, NY",
                headline="Frontend React & TypeScript Developer",
                total_experience_years=2.5,
                linkedin_url="https://linkedin.com/in/marcusreed-ui",
            ),
        ]
    )

    jobs_spec = [
        {
            "title": "Senior Backend & AI Platform Engineer",
            "department": "Platform Engineering",
            "location": "Remote (US)",
            "employment_type": EmploymentType.FULL_TIME.value,
            "experience_min": 4.0,
            "experience_max": 8.0,
            "salary_range": "$155,000 - $185,000",
            "description": (
                "Lead architecture and delivery of scalable FastAPI microservices, PostgreSQL data models, "
                "JWT authentication, and NLP/semantic ranking pipelines using Python, SQLAlchemy, and Docker."
            ),
            "required_skills": ["python", "fastapi", "postgresql", "sqlalchemy", "docker", "jwt"],
            "preferred_skills": ["nlp", "spacy", "sentence transformers", "aws", "ci/cd"],
            "status": JobStatus.OPEN.value,
        },
        {
            "title": "Applied NLP & Machine Learning Engineer",
            "department": "AI Research",
            "location": "San Francisco, CA (Hybrid)",
            "employment_type": EmploymentType.FULL_TIME.value,
            "experience_min": 3.0,
            "experience_max": 6.0,
            "salary_range": "$165,000 - $195,000",
            "description": (
                "Build document intelligence, PDF extraction, named entity recognition, and semantic search "
                "models with PyTorch, spaCy, Sentence Transformers, PyMuPDF, and Python."
            ),
            "required_skills": ["python", "nlp", "spacy", "sentence transformers", "pytorch", "machine learning"],
            "preferred_skills": ["pymupdf", "fastapi", "postgresql", "docker"],
            "status": JobStatus.OPEN.value,
        },
        {
            "title": "Frontend Product Engineer (React & TypeScript)",
            "department": "Product Engineering",
            "location": "New York, NY (Hybrid)",
            "employment_type": EmploymentType.FULL_TIME.value,
            "experience_min": 2.0,
            "experience_max": 5.0,
            "salary_range": "$130,000 - $155,000",
            "description": (
                "Craft accessible recruitment dashboards and analytics visualizations using React, TypeScript, "
                "Tailwind CSS, and REST APIs."
            ),
            "required_skills": ["react", "typescript", "tailwind css", "javascript", "rest api"],
            "preferred_skills": ["next.js", "git", "ci/cd"],
            "status": JobStatus.OPEN.value,
        },
    ]

    jobs: list[Job] = []
    for spec in jobs_spec:
        embed_text = build_job_embedding_text(
            title=spec["title"],
            department=spec["department"],
            description=spec["description"],
            required_skills=spec["required_skills"],
            preferred_skills=spec["preferred_skills"],
        )
        job = Job(
            recruiter_id=recruiter.id,
            **spec,
            job_embedding=compute_embedding(embed_text),
        )
        db.add(job)
        jobs.append(job)
    db.flush()

    resumes_spec = [
        (
            cand1,
            "Alex_Chen_Backend_Resume.pdf",
            [
                "Alex Chen - Senior Backend Engineer",
                "Email: alex.chen@example.com | Phone: 555-010-0142",
                "Summary: 5 years of experience designing Python, FastAPI, SQLAlchemy, and PostgreSQL APIs.",
                "Skills: Python, FastAPI, PostgreSQL, SQLAlchemy, Alembic, Docker, JWT, REST API, AWS, CI/CD, Git",
                "Experience: Senior Backend Engineer at CloudScale (2022 - Present)",
                "Built high-throughput FastAPI services with PostgreSQL, Redis, Docker, and automated CI/CD.",
                "Backend Engineer at DataPulse (2020 - 2022) - Python, Flask, SQL, AWS.",
                "Education: B.S. in Computer Science, UC Davis",
            ],
        ),
        (
            cand2,
            "Priya_Nair_ML_Resume.pdf",
            [
                "Priya Nair - Applied AI & NLP Engineer",
                "Email: priya.nair@example.com | Phone: 555-010-0188",
                "Summary: 4 years of experience in NLP, spaCy, Sentence Transformers, PyTorch, and FastAPI.",
                "Skills: Python, NLP, spaCy, Sentence Transformers, PyTorch, Machine Learning, PyMuPDF, FastAPI, PostgreSQL, Docker",
                "Experience: ML Engineer at LexiAI (2022 - Present)",
                "Developed PDF extraction with PyMuPDF, custom spaCy NER pipelines, and semantic ranking with Sentence Transformers.",
                "Data Scientist at InsightLabs (2020 - 2022) - Scikit-learn, Pandas, NumPy, Python.",
                "Education: M.S. in Data Science, UT Austin",
            ],
        ),
        (
            cand3,
            "Marcus_Reed_Frontend_Resume.pdf",
            [
                "Marcus Reed - Frontend Engineer",
                "Email: marcus.reed@example.com | Phone: 555-010-0194",
                "Summary: 2.5 years of experience building React, TypeScript, and Tailwind CSS web apps.",
                "Skills: React, TypeScript, JavaScript, Tailwind CSS, HTML, CSS, REST API, Git, Next.js",
                "Experience: Frontend Developer at BrightUX (2023 - Present)",
                "Delivered interactive analytics dashboards in React, TypeScript, and Tailwind CSS.",
                "Education: B.S. in Software Engineering, NYU",
            ],
        ),
    ]

    resumes: dict[str, Resume] = {}
    for user, fname, lines in resumes_spec:
        pdf_path = settings.upload_path / f"seed_{user.id}_{fname}"
        size = _create_sample_pdf(pdf_path, lines)
        resume = Resume(
            candidate_id=user.id,
            file_name=fname,
            file_path=str(pdf_path),
            file_size_bytes=size,
            is_primary=True,
        )
        db.add(resume)
        db.flush()
        process_resume_in_db(db, resume)
        resumes[user.email] = resume

    app_specs = [
        (jobs[0], cand1, resumes[cand1.email], ApplicationStage.INTERVIEW.value, "Strong FastAPI + PostgreSQL alignment."),
        (jobs[0], cand2, resumes[cand2.email], ApplicationStage.SHORTLISTED.value, "Great Python & NLP bonus skills."),
        (jobs[0], cand3, resumes[cand3.email], ApplicationStage.SCREENING.value, "Frontend heavy profile."),
        (jobs[1], cand2, resumes[cand2.email], ApplicationStage.OFFER.value, "Exact match on PyMuPDF + spaCy + embeddings."),
        (jobs[1], cand1, resumes[cand1.email], ApplicationStage.APPLIED.value, None),
        (jobs[2], cand3, resumes[cand3.email], ApplicationStage.SHORTLISTED.value, "Solid React + TypeScript portfolio."),
    ]

    created_apps: list[Application] = []
    for job, cand, resume, stage, note in app_specs:
        app = Application(
            job_id=job.id,
            candidate_id=cand.id,
            resume_id=resume.id,
            stage=stage,
            recruiter_notes=note,
        )
        score_application(db, app, job, resume)
        db.add(app)
        db.flush()
        db.add(
            ApplicationStageLog(
                application_id=app.id,
                changed_by=recruiter.id,
                from_stage=None,
                to_stage=stage,
                note=note or "Initial application submitted",
            )
        )
        created_apps.append(app)

    db.commit()
    for job in jobs:
        recalculate_job_rankings(db, job.id, rescore=False)

    now = datetime.now(timezone.utc)
    db.add_all(
        [
            Interview(
                application_id=created_apps[0].id,
                scheduled_by=recruiter.id,
                interviewer_name="Jordan Blake & Staff Architect",
                scheduled_at=now + timedelta(days=2, hours=3),
                duration_minutes=60,
                interview_type=InterviewType.SYSTEM_DESIGN.value,
                meeting_link="https://meet.intellihire.ai/room/backend-arch-01",
                status=InterviewStatus.SCHEDULED.value,
            ),
            Interview(
                application_id=created_apps[3].id,
                scheduled_by=recruiter.id,
                interviewer_name="Dr. Maya Lin",
                scheduled_at=now - timedelta(days=2),
                duration_minutes=45,
                interview_type=InterviewType.TECHNICAL.value,
                meeting_link="https://meet.intellihire.ai/room/nlp-deepdive-02",
                status=InterviewStatus.COMPLETED.value,
                feedback="Deep hands-on expertise in spaCy pipelines, PyMuPDF, and vector ranking.",
                rating=5,
            ),
        ]
    )
    db.commit()
    logger.info("Demo data seeded successfully.")
