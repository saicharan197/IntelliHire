import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.profiles import RecruiterProfileOut


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class CandidateProfileUpdate(BaseModel):
    phone: str | None = None
    location: str | None = None
    headline: str | None = None
    total_experience_years: float | None = Field(default=None, ge=0, le=60)
    linkedin_url: str | None = None
    portfolio_url: str | None = None


class CandidateProfileOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    phone: str | None = None
    location: str | None = None
    headline: str | None = None
    total_experience_years: float = 0.0
    linkedin_url: str | None = None
    portfolio_url: str | None = None
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserOut(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    created_at: datetime
    candidate_profile: CandidateProfileOut | None = None
    recruiter_profile: RecruiterProfileOut | None = None

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut


class AccessTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class AdminUserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    role: Literal["admin", "recruiter", "candidate"] = "recruiter"


class AdminUserUpdate(BaseModel):
    role: Literal["admin", "recruiter", "candidate"] | None = None
    is_active: bool | None = None
