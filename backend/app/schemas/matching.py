import uuid

from pydantic import BaseModel, Field


class MatchPreviewRequest(BaseModel):
    job_id: uuid.UUID
    resume_id: uuid.UUID


class MatchPreviewResponse(BaseModel):
    job_id: uuid.UUID
    job_title: str
    resume_id: uuid.UUID
    candidate_id: uuid.UUID
    ai_match_score: float
    semantic_similarity_score: float
    skill_match_score: float
    experience_score: float
    education_score: float
    matched_skills: list[str]
    missing_skills: list[str]
    ai_summary: str


class MatchResultOut(BaseModel):
    id: uuid.UUID
    job_id: uuid.UUID
    resume_id: uuid.UUID
    ai_match_score: float
    semantic_similarity_score: float
    skill_match_score: float
    experience_score: float
    education_score: float
    matched_skills: list[str]
    missing_skills: list[str]
    explanation: str

    model_config = {"from_attributes": True}


class CandidateRecommendationOut(BaseModel):
    candidate_id: uuid.UUID
    candidate_name: str
    candidate_email: str
    resume_id: uuid.UUID
    resume_file_name: str
    estimated_experience_years: float
    ai_match_score: float
    semantic_similarity_score: float
    skill_match_score: float
    experience_score: float
    education_score: float
    matched_skills: list[str]
    missing_skills: list[str]
    ai_summary: str
    already_applied: bool = False


class JobRecommendationOut(BaseModel):
    job_id: uuid.UUID
    title: str
    department: str
    location: str
    salary_range: str | None = None
    ai_match_score: float
    semantic_similarity_score: float
    skill_match_score: float
    experience_score: float
    education_score: float
    matched_skills: list[str]
    missing_skills: list[str]
    ai_summary: str
    already_applied: bool = False
