"""Portable style templates, immutable project snapshots and scoped AI traces."""
from alembic import op
import sqlalchemy as sa

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("projects", sa.Column("template_snapshot", sa.JSON(), nullable=True))
    op.create_table("design_templates",
        sa.Column("id", sa.String(), primary_key=True), sa.Column("name", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False), sa.Column("spec", sa.JSON(), nullable=False),
        sa.Column("fonts", sa.JSON(), nullable=False), sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False))
    op.create_table("pending_template_purges", sa.Column("template_id", sa.String(), primary_key=True),
                    sa.Column("created_at", sa.String(), nullable=False))
    connection = op.get_bind()
    for table_name, column_name in (("projects", "presentation"), ("runs", "artifacts")):
        table = sa.table(table_name, sa.column("id", sa.String()), sa.column(column_name, sa.JSON()))
        for row in connection.execute(sa.select(table)).mappings().all():
            value = row[column_name]
            deck = value.get("compose") if table_name == "runs" and value else value
            if deck and deck.get("schema_version") in ("1.0", "1.1", "1.2", "1.3"):
                upgraded = {**deck, "schema_version": "1.4"}
                connection.execute(table.update().where(table.c.id == row["id"]).values(**{
                    column_name: {**value, "compose": upgraded} if table_name == "runs" else upgraded}))


def downgrade():
    raise RuntimeError("Restore a backup to avoid losing saved templates or AI provenance")
