"""Add persisted requirement analyses and daily quota reservations.

Revision ID: 0004_analyses
Revises: 0003_projects_requirements
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004_analyses"
down_revision: str | None = "0003_projects_requirements"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "analyses",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "requirement_id",
            sa.String(length=36),
            sa.ForeignKey("requirements.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "version_id",
            sa.String(length=36),
            sa.ForeignKey("requirement_versions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "requested_by",
            sa.String(length=255),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("idempotency_key", sa.String(length=255), nullable=False),
        sa.Column("request_hash", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("result", sa.JSON().with_variant(postgresql.JSONB(), "postgresql")),
        sa.Column("error_code", sa.String(length=64)),
        sa.Column("error_message", sa.String(length=500)),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("model_id", sa.String(length=128), nullable=False),
        sa.Column("prompt_version", sa.String(length=32), nullable=False),
        sa.Column("prompt_hash", sa.String(length=64), nullable=False),
        sa.Column("schema_version", sa.String(length=32), nullable=False),
        sa.Column("schema_hash", sa.String(length=64), nullable=False),
        sa.Column("strategy", sa.String(length=32), nullable=False),
        sa.Column("tokens_in", sa.Integer()),
        sa.Column("tokens_out", sa.Integer()),
        sa.Column("latency_ms", sa.Integer()),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("is_fake", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.UniqueConstraint(
            "requested_by", "idempotency_key", name="uq_analyses_actor_idempotency"
        ),
        sa.CheckConstraint(
            "status IN ('PROCESSANDO', 'CONCLUIDA', 'FALHA')", name="ck_analyses_status"
        ),
        sa.CheckConstraint("latency_ms IS NULL OR latency_ms >= 0", name="ck_analyses_latency"),
    )
    op.create_index(
        "ix_analyses_version_created_id", "analyses", ["version_id", "started_at", "id"]
    )
    op.create_index(
        "ix_analyses_requirement_created_id",
        "analyses",
        ["requirement_id", "started_at", "id"],
    )
    op.create_table(
        "usage_daily",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("scope_id", sa.String(length=36), nullable=False),
        sa.Column("utc_date", sa.Date(), nullable=False),
        sa.Column("reserved_calls", sa.Integer(), nullable=False, server_default="0"),
        sa.UniqueConstraint("scope_id", "utc_date", name="uq_usage_daily_scope_date"),
        sa.CheckConstraint(
            "reserved_calls >= 0", name="ck_usage_daily_reserved_nonnegative"
        ),
    )


def downgrade() -> None:
    op.drop_table("usage_daily")
    op.drop_index("ix_analyses_requirement_created_id", table_name="analyses")
    op.drop_index("ix_analyses_version_created_id", table_name="analyses")
    op.drop_table("analyses")
