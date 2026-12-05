"""Custom design/image prompt IR 1.3 and crash-recoverable permanent deletion."""
from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("pending_purges", sa.Column("project_id", sa.String(), primary_key=True),
                    sa.Column("created_at", sa.String(), nullable=False))
    connection = op.get_bind()
    for table_name, column_name in (("projects", "presentation"), ("runs", "artifacts")):
        table = sa.table(table_name, sa.column("id", sa.String()), sa.column(column_name, sa.JSON()))
        for row in connection.execute(sa.select(table)).mappings().all():
            value = row[column_name]
            deck = value.get("compose") if table_name == "runs" and value else value
            if deck and deck.get("schema_version") in ("1.0", "1.1", "1.2"):
                upgraded = {**deck, "schema_version": "1.3"}
                connection.execute(table.update().where(table.c.id == row["id"]).values(**{
                    column_name: {**value, "compose": upgraded} if table_name == "runs" else upgraded}))


def downgrade():
    raise RuntimeError("Restore a backup to avoid losing custom layouts and image prompts")
