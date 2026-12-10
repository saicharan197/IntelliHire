import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models.user import User, UserRole
from app.schemas.analytics import (
    AnalyticsOverview,
    FunnelStagePoint,
    HiringTrendPoint,
    ScoreBucketPoint,
    TopJobMetric,
)
from app.services import analytics_service

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview", response_model=AnalyticsOverview)
def overview(
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    return analytics_service.get_overview(db, current_user)


@router.get("/funnel", response_model=list[FunnelStagePoint])
def funnel(
    job_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    return analytics_service.get_funnel(db, current_user, job_id=job_id)


@router.get("/score-distribution", response_model=list[ScoreBucketPoint])
def score_distribution(
    job_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    return analytics_service.get_score_distribution(db, current_user, job_id=job_id)


@router.get("/hiring-trends", response_model=list[HiringTrendPoint])
def hiring_trends(
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    return analytics_service.get_hiring_trends(db, current_user)


@router.get("/top-jobs", response_model=list[TopJobMetric])
def top_jobs(
    current_user: User = Depends(require_roles(UserRole.RECRUITER.value, UserRole.ADMIN.value)),
    db: Session = Depends(get_db),
):
    return analytics_service.get_top_jobs(db, current_user)
