"""Persist explainable match analyses and education scores."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0002_matching_results"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSONB_VARIANT = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    # Idempotent: app startup (Base.metadata.create_all) may have already
    # created match_results on dev databases stamped at 0001.
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    app_columns = {col["name"] for col in inspector.get_columns("applications")}
    if "education_score" not in app_columns:
        op.add_column("applications", sa.Column("education_score", sa.Float(), nullable=False, server_default="0"))

    if "match_results" not in inspector.get_table_names():
        op.create_table(
            "match_results",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("job_id", sa.Uuid(as_uuid=True), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
            sa.Column("resume_id", sa.Uuid(as_uuid=True), sa.ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False),
            sa.Column("ai_match_score", sa.Float(), nullable=False),
            sa.Column("semantic_similarity_score", sa.Float(), nullable=False),
            sa.Column("skill_match_score", sa.Float(), nullable=False),
            sa.Column("experience_score", sa.Float(), nullable=False),
            sa.Column("education_score", sa.Float(), nullable=False),
            sa.Column("matched_skills", JSONB_VARIANT, nullable=False),
            sa.Column("missing_skills", JSONB_VARIANT, nullable=False),
            sa.Column("explanation", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("job_id", "resume_id", name="uq_match_result_job_resume"),
        )
        op.create_index("ix_match_results_job_id", "match_results", ["job_id"])
        op.create_index("ix_match_results_resume_id", "match_results", ["resume_id"])
    else:
        existing_indexes = {ix["name"] for ix in inspector.get_indexes("match_results")}
        if "ix_match_results_job_id" not in existing_indexes:
            op.create_index("ix_match_results_job_id", "match_results", ["job_id"])
        if "ix_match_results_resume_id" not in existing_indexes:
            op.create_index("ix_match_results_resume_id", "match_results", ["resume_id"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "match_results" in inspector.get_table_names():
        existing_indexes = {ix["name"] for ix in inspector.get_indexes("match_results")}
        if "ix_match_results_resume_id" in existing_indexes:
            op.drop_index("ix_match_results_resume_id", table_name="match_results")
        if "ix_match_results_job_id" in existing_indexes:
            op.drop_index("ix_match_results_job_id", table_name="match_results")
        op.drop_table("match_results")
    app_columns = {col["name"] for col in inspector.get_columns("applications")}
    if "education_score" in app_columns:
        op.drop_column("applications", "education_score")