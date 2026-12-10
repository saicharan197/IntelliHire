import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class InterviewCreate(BaseModel):
    application_id: uuid.UUID
    interviewer_name: str = Field(min_length=2, max_length=150)
    scheduled_at: datetime
    duration_minutes: int = Field(default=45, ge=15, le=240)
    interview_type: Literal["screening", "technical", "system_design", "hr", "final"] = "technical"
    meeting_link: str | None = Field(default=None, max_length=500)


class InterviewUpdate(BaseModel):
    interviewer_name: str | None = Field(default=None, min_length=2, max_length=150)
    scheduled_at: datetime | None = None
    duration_minutes: int | None = Field(default=None, ge=15, le=240)
    interview_type: Literal["screening", "technical", "system_design", "hr", "final"] | None = None
    meeting_link: str | None = Field(default=None, max_length=500)
    status: Literal["scheduled", "completed", "cancelled", "rescheduled"] | None = None
    feedback: str | None = Field(default=None, max_length=4000)
    rating: int | None = Field(default=None, ge=1, le=5)


class InterviewOut(BaseModel):
    id: uuid.UUID
    application_id: uuid.UUID
    scheduled_by: uuid.UUID
    job_title: str | None = None
    candidate_name: str | None = None
    candidate_email: str | None = None
    interviewer_name: str
    scheduled_at: datetime
    duration_minutes: int
    interview_type: str
    meeting_link: str | None = None
    status: str
    feedback: str | None = None
    rating: int | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
