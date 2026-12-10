import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class JobCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    department: str = Field(default="Engineering", max_length=120)
    location: str = Field(default="Remote", max_length=150)
    employment_type: Literal["full_time", "part_time", "contract", "internship"] = "full_time"
    experience_min: float = Field(default=0.0, ge=0, le=40)
    experience_max: float = Field(default=5.0, ge=0, le=50)
    salary_range: str | None = Field(default=None, max_length=100)
    description: str = Field(min_length=20)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    status: Literal["draft", "open", "paused", "closed"] = "open"


class JobUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    department: str | None = Field(default=None, max_length=120)
    location: str | None = Field(default=None, max_length=150)
    employment_type: Literal["full_time", "part_time", "contract", "internship"] | None = None
    experience_min: float | None = Field(default=None, ge=0, le=40)
    experience_max: float | None = Field(default=None, ge=0, le=50)
    salary_range: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, min_length=20)
    required_skills: list[str] | None = None
    preferred_skills: list[str] | None = None
    status: Literal["draft", "open", "paused", "closed"] | None = None


class JobStatusUpdate(BaseModel):
    status: Literal["draft", "open", "paused", "closed"]


class JobOut(BaseModel):
    id: uuid.UUID
    recruiter_id: uuid.UUID
    recruiter_name: str | None = None
    title: str
    department: str
    location: str
    employment_type: str
    experience_min: float
    experience_max: float
    salary_range: str | None = None
    description: str
    required_skills: list[str]
    preferred_skills: list[str]
    status: str
    applicant_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
