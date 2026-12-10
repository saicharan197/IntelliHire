import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ParsedResumeData(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    skills: list[str] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    experience: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    urls: list[str] = Field(default_factory=list)
    organizations: list[str] = Field(default_factory=list)
    estimated_experience_years: float = 0.0
    summary_snippet: str = ""


class ResumeOut(BaseModel):
    id: uuid.UUID
    candidate_id: uuid.UUID
    file_name: str
    file_size_bytes: int
    raw_text: str | None = None
    parsed_data: dict[str, Any] | None = None
    extracted_skills: list[str]
    estimated_experience_years: float
    parsing_status: str
    parsing_error: str | None = None
    is_primary: bool
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)
