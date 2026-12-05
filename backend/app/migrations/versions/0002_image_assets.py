"""Project-scoped raster assets and backward-compatible IR 1.1."""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("image_assets",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("project_id", sa.String(), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("media_type", sa.String(), nullable=False),
        sa.Column("width", sa.Integer(), nullable=False),
        sa.Column("height", sa.Integer(), nullable=False),
        sa.Column("byte_size", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False))
    op.create_index("ix_image_assets_project_id", "image_assets", ["project_id"])
    connection = op.get_bind()
    projects = sa.table("projects", sa.column("id", sa.String()), sa.column("presentation", sa.JSON()))
    runs = sa.table("runs", sa.column("id", sa.String()), sa.column("artifacts", sa.JSON()))
    for row in connection.execute(sa.select(projects)).mappings().all():
        presentation = row["presentation"]
        if presentation and presentation.get("schema_version") == "1.0":
            connection.execute(projects.update().where(projects.c.id == row["id"]).values(presentation={**presentation, "schema_version": "1.1"}))
    for row in connection.execute(sa.select(runs)).mappings().all():
        artifacts = row["artifacts"]
        if artifacts.get("compose", {}).get("schema_version") == "1.0":
            connection.execute(runs.update().where(runs.c.id == row["id"]).values(artifacts={**artifacts, "compose": {**artifacts["compose"], "schema_version": "1.1"}}))


def downgrade():
    raise RuntimeError("IR 1.1 image projects cannot be downgraded losslessly; restore a backup instead")
