"""Reversible project trash and embedded fonts; compatible IR 1.2."""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("projects", sa.Column("deleted_at", sa.String(), nullable=True))
    op.create_table("font_assets",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("project_id", sa.String(), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("family", sa.String(), nullable=False),
        sa.Column("byte_size", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False))
    op.create_index("ix_font_assets_project_id", "font_assets", ["project_id"])
    connection = op.get_bind()
    for table_name, column_name in (("projects", "presentation"), ("runs", "artifacts")):
        table = sa.table(table_name, sa.column("id", sa.String()), sa.column(column_name, sa.JSON()))
        for row in connection.execute(sa.select(table)).mappings().all():
            value = row[column_name]
            deck = value.get("compose") if table_name == "runs" and value else value
            if deck and deck.get("schema_version") in ("1.0", "1.1"):
                upgraded = {**deck, "schema_version": "1.2"}
                connection.execute(table.update().where(table.c.id == row["id"]).values(**{
                    column_name: {**value, "compose": upgraded} if table_name == "runs" else upgraded}))


def downgrade():
    raise RuntimeError("Restore a backup to avoid losing font and trash metadata")
