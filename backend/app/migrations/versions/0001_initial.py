"""Initial project and pipeline storage."""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("projects", sa.Column("id", sa.String(), primary_key=True), sa.Column("brief", sa.JSON(), nullable=False), sa.Column("presentation", sa.JSON(), nullable=True), sa.Column("revision", sa.Integer(), nullable=False), sa.Column("created_at", sa.String(), nullable=False), sa.Column("updated_at", sa.String(), nullable=False))
    op.create_table("runs", sa.Column("id", sa.String(), primary_key=True), sa.Column("project_id", sa.String(), sa.ForeignKey("projects.id"), nullable=False), sa.Column("status", sa.String(), nullable=False), sa.Column("stage", sa.String(), nullable=False), sa.Column("progress", sa.Integer(), nullable=False), sa.Column("sequence", sa.Integer(), nullable=False), sa.Column("input", sa.JSON(), nullable=False), sa.Column("provider", sa.String(), nullable=False), sa.Column("model", sa.String(), nullable=False), sa.Column("artifacts", sa.JSON(), nullable=False), sa.Column("attempts", sa.JSON(), nullable=False), sa.Column("error", sa.String(), nullable=True), sa.Column("created_at", sa.String(), nullable=False), sa.Column("updated_at", sa.String(), nullable=False))
    op.create_index("ix_runs_project_id", "runs", ["project_id"])


def downgrade():
    op.drop_table("runs")
    op.drop_table("projects")
