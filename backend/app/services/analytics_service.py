from collections import defaultdict
import uuid

from sqlalchemy.orm import Session

from app.models.application import Application, ApplicationStage
from app.models.interview import Interview, InterviewStatus
from app.models.job import Job, JobStatus
from app.models.user import User, UserRole
from app.schemas.analytics import (
    AnalyticsOverview,
    FunnelStagePoint,
    HiringTrendPoint,
    ScoreBucketPoint,
    TopJobMetric,
)

STAGE_LABELS = [
    (ApplicationStage.APPLIED.value, "Applied"),
    (ApplicationStage.SCREENING.value, "Screening"),
    (ApplicationStage.SHORTLISTED.value, "Shortlisted"),
    (ApplicationStage.INTERVIEW.value, "Interview"),
    (ApplicationStage.OFFER.value, "Offer"),
    (ApplicationStage.HIRED.value, "Hired"),
    (ApplicationStage.REJECTED.value, "Rejected"),
]


def _scoped_jobs_query(db: Session, user: User):
    query = db.query(Job)
    if user.role == UserRole.RECRUITER.value:
        query = query.filter(Job.recruiter_id == user.id)
    return query


def _scoped_apps_query(db: Session, user: User, job_id: uuid.UUID | None = None):
    query = db.query(Application).join(Job, Application.job_id == Job.id)
    if user.role == UserRole.RECRUITER.value:
        query = query.filter(Job.recruiter_id == user.id)
    if job_id is not None:
        query = query.filter(Application.job_id == job_id)
    return query


def get_overview(db: Session, user: User) -> AnalyticsOverview:
    jobs = _scoped_jobs_query(db, user).all()
    apps = _scoped_apps_query(db, user).all()

    open_jobs = sum(1 for j in jobs if j.status == JobStatus.OPEN.value)
    total_candidates = (
        db.query(User).filter(User.role == UserRole.CANDIDATE.value).count()
        if user.role == UserRole.ADMIN.value
        else len({a.candidate_id for a in apps})
    )
    avg_score = round(sum(a.ai_match_score for a in apps) / len(apps), 1) if apps else 0.0
    hired_count = sum(1 for a in apps if a.stage == ApplicationStage.HIRED.value)

    app_ids = [a.id for a in apps]
    interviews_scheduled = 0
    if app_ids:
        interviews_scheduled = (
            db.query(Interview)
            .filter(
                Interview.application_id.in_(app_ids),
                Interview.status == InterviewStatus.SCHEDULED.value,
            )
            .count()
        )

    return AnalyticsOverview(
        total_jobs=len(jobs),
        open_jobs=open_jobs,
        total_candidates=total_candidates,
        total_applications=len(apps),
        avg_match_score=avg_score,
        interviews_scheduled=interviews_scheduled,
        hired_count=hired_count,
    )


def get_funnel(db: Session, user: User, job_id: uuid.UUID | None = None) -> list[FunnelStagePoint]:
    apps = _scoped_apps_query(db, user, job_id=job_id).all()
    counts: dict[str, int] = defaultdict(int)
    for app in apps:
        counts[app.stage] += 1

    return [
        FunnelStagePoint(stage=stage_key, label=label, count=counts[stage_key])
        for stage_key, label in STAGE_LABELS
    ]


def get_score_distribution(db: Session, user: User, job_id: uuid.UUID | None = None) -> list[ScoreBucketPoint]:
    apps = _scoped_apps_query(db, user, job_id=job_id).all()
    buckets = [
        ("0-39%", 0, 40),
        ("40-59%", 40, 60),
        ("60-74%", 60, 75),
        ("75-89%", 75, 90),
        ("90-100%", 90, 101),
    ]
    results = []
    for label, low, high in buckets:
        count = sum(1 for a in apps if low <= a.ai_match_score < high)
        results.append(ScoreBucketPoint(range_label=label, count=count))
    return results


def get_hiring_trends(db: Session, user: User) -> list[HiringTrendPoint]:
    apps = _scoped_apps_query(db, user).all()
    grouped: dict[str, dict[str, int]] = defaultdict(lambda: {"applications": 0, "shortlisted": 0, "hired": 0})
    for app in apps:
        period = app.applied_at.strftime("%Y-%m-%d")
        grouped[period]["applications"] += 1
        if app.stage in {
            ApplicationStage.SHORTLISTED.value,
            ApplicationStage.INTERVIEW.value,
            ApplicationStage.OFFER.value,
            ApplicationStage.HIRED.value,
        }:
            grouped[period]["shortlisted"] += 1
        if app.stage == ApplicationStage.HIRED.value:
            grouped[period]["hired"] += 1

    return [
        HiringTrendPoint(
            period=period,
            applications=vals["applications"],
            shortlisted=vals["shortlisted"],
            hired=vals["hired"],
        )
        for period, vals in sorted(grouped.items())
    ]


def get_top_jobs(db: Session, user: User) -> list[TopJobMetric]:
    jobs = _scoped_jobs_query(db, user).all()
    metrics: list[TopJobMetric] = []
    for job in jobs:
        apps = job.applications or []
        avg = round(sum(a.ai_match_score for a in apps) / len(apps), 1) if apps else 0.0
        hired = sum(1 for a in apps if a.stage == ApplicationStage.HIRED.value)
        metrics.append(
            TopJobMetric(
                job_id=str(job.id),
                title=job.title,
                applicants=len(apps),
                avg_score=avg,
                hired=hired,
            )
        )
    metrics.sort(key=lambda m: (-m.applicants, -m.avg_score))
    return metrics[:6]
