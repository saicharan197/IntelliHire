from pydantic import BaseModel


class AnalyticsOverview(BaseModel):
    total_jobs: int
    open_jobs: int
    total_candidates: int
    total_applications: int
    avg_match_score: float
    interviews_scheduled: int
    hired_count: int


class FunnelStagePoint(BaseModel):
    stage: str
    label: str
    count: int


class ScoreBucketPoint(BaseModel):
    range_label: str
    count: int


class HiringTrendPoint(BaseModel):
    period: str
    applications: int
    shortlisted: int
    hired: int


class TopJobMetric(BaseModel):
    job_id: str
    title: str
    applicants: int
    avg_score: float
    hired: int
