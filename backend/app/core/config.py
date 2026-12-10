from functools import lru_cache
from pathlib import Path
import secrets
from typing import List

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    PROJECT_NAME: str = "IntelliHire – AI-Powered Recruitment Management System"
    PROJECT_DESCRIPTION: str = (
        "Modular FastAPI backend for IntelliHire with JWT RBAC authentication, "
        "PostgreSQL/SQLAlchemy ORM, Alembic migrations, PyMuPDF + spaCy resume parsing, "
        "Sentence Transformer semantic matching, candidate ranking, interviews, and analytics."
    )
    API_V1_PREFIX: str = "/api/v1"

    # Set PostgreSQL URL in environment/.env (defaults to local SQLite only if unset)
    DATABASE_URL: str = "sqlite:///./backend/intellihire.db"

    # Loaded from JWT_SECRET_KEY environment variable; generated ephemerally only if unset
    JWT_SECRET_KEY: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    SPACY_MODEL: str = "en_core_web_sm"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    MATCH_WEIGHT_SEMANTIC: float = Field(default=0.30, ge=0)
    MATCH_WEIGHT_SKILLS: float = Field(default=0.35, ge=0)
    MATCH_WEIGHT_EXPERIENCE: float = Field(default=0.20, ge=0)
    MATCH_WEIGHT_EDUCATION: float = Field(default=0.15, ge=0)
    UPLOAD_DIR: str = "backend/uploads/resumes"
    MAX_RESUME_SIZE_MB: int = 5

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Optional seed passwords supplied via environment variables (never hardcoded)
    SEED_ADMIN_PASSWORD: str | None = None
    SEED_RECRUITER_PASSWORD: str | None = None
    SEED_CANDIDATE_PASSWORD: str | None = None

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_match_weights(self) -> "Settings":
        weights = (
            self.MATCH_WEIGHT_SEMANTIC,
            self.MATCH_WEIGHT_SKILLS,
            self.MATCH_WEIGHT_EXPERIENCE,
            self.MATCH_WEIGHT_EDUCATION,
        )
        if sum(weights) <= 0:
            raise ValueError("At least one matching score weight must be greater than zero.")
        return self

    @field_validator("DATABASE_URL", mode="after")
    @classmethod
    def resolve_relative_sqlite(cls, v: str) -> str:
        prefix = "sqlite:///./"
        if v.startswith(prefix):
            rel = v[len(prefix):]
            return f"sqlite:///{(PROJECT_ROOT / rel).as_posix()}"
        return v

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def upload_path(self) -> Path:
        path = Path(self.UPLOAD_DIR)
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
