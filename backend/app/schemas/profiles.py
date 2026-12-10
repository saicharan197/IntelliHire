import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RecruiterProfileUpdate(BaseModel):
    company_name: str | None = Field(default=None, min_length=2, max_length=150)
    department: str | None = Field(default=None, min_length=2, max_length=120)
    job_title: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=40)
    linkedin_url: str | None = Field(default=None, max_length=255)
    bio: str | None = Field(default=None, max_length=2000)


class RecruiterProfileOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    company_name: str
    department: str
    job_title: str
    phone: str | None = None
    linkedin_url: str | None = None
    bio: str | None = None
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CandidateSummaryOut(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    is_active: bool
    phone: str | None = None
    location: str | None = None
    headline: str | None = None
    total_experience_years: float = 0.0
    linkedin_url: str | None = None
    portfolio_url: str | None = None
    resume_count: int = 0
    primary_skills: list[str] = Field(default_factory=list)


class RecruiterSummaryOut(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    is_active: bool
    company_name: str = "IntelliHire Talent Team"
    department: str = "Talent Acquisition"
    job_title: str = "Technical Recruiter"
    phone: str | None = None
    linkedin_url: str | None = None
    bio: str | None = None
    jobs_posted_count: int = 0
