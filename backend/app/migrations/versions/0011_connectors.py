"""Additive IR 1.8 connectors; existing content and legacy runs are preserved."""
from alembic import op
import sqlalchemy as sa

revision = '0011'
down_revision = '0010'
branch_labels = depends_on = None


def upgrade():
    connection = op.get_bind()
    for name, column in (('projects', 'presentation'), ('runs', 'artifacts')):
        table = sa.table(name, sa.column('id', sa.String()), sa.column(column, sa.JSON()))
        for row in connection.execute(sa.select(table)).mappings().all():
            value = row[column]
            deck = value if name == 'projects' else (value or {}).get('compose')
            if not deck or deck.get('schema_version') not in ('1.0', '1.1', '1.2', '1.3', '1.4', '1.5', '1.6', '1.7'):
                continue
            updated = {**deck, 'schema_version': '1.8'}
            connection.execute(table.update().where(table.c.id == row['id']).values({column: updated if name == 'projects' else {**value, 'compose': updated}}))


def downgrade():
    raise RuntimeError('IR 1.8 migration is forward-only')
