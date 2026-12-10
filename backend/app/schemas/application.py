import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ApplicationCreate(BaseModel):
    job_id: uuid.UUID
    resume_id: uuid.UUID


class ApplicationStageUpdate(BaseModel):
    stage: Literal[
        "applied",
        "screening",
        "shortlisted",
        "interview",
        "offer",
        "hired",
        "rejected",
    ]
    note: str | None = Field(default=None, max_length=2000)
    recruiter_notes: str | None = Field(default=None, max_length=4000)


class StageLogOut(BaseModel):
    id: uuid.UUID
    from_stage: str | None = None
    to_stage: str
    note: str | None = None
    changed_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ApplicationOut(BaseModel):
    id: uuid.UUID
    job_id: uuid.UUID
    job_title: str | None = None
    job_department: str | None = None
    job_location: str | None = None
    candidate_id: uuid.UUID
    candidate_name: str | None = None
    candidate_email: str | None = None
    resume_id: uuid.UUID
    resume_file_name: str | None = None
    extracted_skills: list[str] = Field(default_factory=list)
    estimated_experience_years: float = 0.0
    stage: str
    ai_match_score: float
    semantic_similarity_score: float
    skill_match_score: float
    experience_score: float
    education_score: float
    matched_skills: list[str]
    missing_skills: list[str]
    ai_summary: str | None = None
    rank_position: int | None = None
    recruiter_notes: str | None = None
    applied_at: datetime
    updated_at: datetime
    stage_logs: list[StageLogOut] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
