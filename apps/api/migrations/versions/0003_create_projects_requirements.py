"""Create workspace projects and immutable requirement versions.

Revision ID: 0003_projects_requirements
Revises: 0002_create_workspaces
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_projects_requirements"
down_revision: str | None = "0002_create_workspaces"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "projects",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "workspace_id",
            sa.String(length=36),
            sa.ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("context", sa.Text(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False, server_default="1"),
        sa.Column(
            "created_by",
            sa.String(length=255),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("revision >= 1", name="ck_projects_revision_positive"),
    )
    op.create_index(
        "ix_projects_workspace_created_id", "projects", ["workspace_id", "created_at", "id"]
    )

    op.create_table(
        "requirements",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "project_id",
            sa.String(length=36),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        # Added as a deferred FK after requirement_versions exists.
        sa.Column("current_version_id", sa.String(length=36), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False, server_default="1"),
        sa.Column(
            "created_by",
            sa.String(length=255),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("revision >= 1", name="ck_requirements_revision_positive"),
    )
    op.create_index(
        "ix_requirements_project_created_id",
        "requirements",
        ["project_id", "created_at", "id"],
    )

    op.create_table(
        "requirement_versions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "requirement_id",
            sa.String(length=36),
            sa.ForeignKey("requirements.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=150), nullable=False),
        sa.Column("story", sa.String(length=10000), nullable=False),
        sa.Column("context_snapshot", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "created_by",
            sa.String(length=255),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("requirement_id", "number", name="uq_requirement_versions_number"),
        sa.CheckConstraint("number >= 1", name="ck_requirement_versions_number_positive"),
    )
    op.create_index(
        "ix_requirement_versions_history",
        "requirement_versions",
        ["requirement_id", "created_at", "id"],
    )
    with op.batch_alter_table("requirements") as batch_op:
        batch_op.create_foreign_key(
            "fk_requirements_current_version_id",
            "requirement_versions",
            ["current_version_id"],
            ["id"],
            deferrable=True,
            initially="DEFERRED",
        )


def downgrade() -> None:
    with op.batch_alter_table("requirements") as batch_op:
        batch_op.drop_constraint("fk_requirements_current_version_id", type_="foreignkey")
    op.drop_index("ix_requirement_versions_history", table_name="requirement_versions")
    op.drop_table("requirement_versions")
    op.drop_index("ix_requirements_project_created_id", table_name="requirements")
    op.drop_table("requirements")
    op.drop_index("ix_projects_workspace_created_id", table_name="projects")
    op.drop_table("projects")
