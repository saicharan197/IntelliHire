from contextlib import asynccontextmanager
import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.models  # noqa: F401
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.exceptions import register_exception_handlers
from app.core.seed import seed_demo_data

logging.basicConfig(level=logging.INFO)
settings = get_settings()

OPENAPI_TAGS = [
    {"name": "Health", "description": "Service liveness and readiness probe"},
    {"name": "Authentication", "description": "User registration, JWT login, token refresh, and profile"},
    {"name": "Users", "description": "Admin user management and role assignment"},
    {"name": "Candidates", "description": "Candidate profile management and talent directory"},
    {"name": "Recruiters", "description": "Recruiter profiles and hiring team management"},
    {"name": "Jobs", "description": "Job requisition CRUD, lifecycle status, and embeddings"},
    {"name": "Resumes", "description": "PDF upload, PyMuPDF text extraction, and spaCy NLP parsing"},
    {"name": "Applications & Matching", "description": "Job applications, ATS stage tracking, and stage audit logs"},
    {"name": "AI Matching", "description": "Semantic matching previews, candidate ranking, and job/candidate recommendations"},
    {"name": "Interviews", "description": "Interview scheduling, outcomes, and scorecard feedback"},
    {"name": "Analytics", "description": "Hiring funnel, score distribution, and recruitment KPIs"},
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.upload_path
    Base.metadata.create_all(bind=engine)
    if os.getenv("INTELLIHIRE_SKIP_SEED") != "1":
        db = SessionLocal()
        try:
            seed_demo_data(db)
        finally:
            db.close()
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    description=settings.PROJECT_DESCRIPTION,
    version="1.0.0",
    openapi_tags=OPENAPI_TAGS,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

register_exception_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "IntelliHire API"}
