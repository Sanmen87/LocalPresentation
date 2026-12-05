"""Additive IR 1.7 provenance. Legacy run execution remains unchanged."""
from alembic import op
import sqlalchemy as sa

revision = '0008'
down_revision = '0007'
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    for table_name, column_name in (('projects', 'presentation'), ('runs', 'artifacts')):
        table = sa.table(table_name, sa.column('id', sa.String()), sa.column(column_name, sa.JSON()))
        for row in connection.execute(sa.select(table)).mappings().all():
            value = row[column_name]
            deck = value if table_name == 'projects' else (value or {}).get('compose')
            if not deck or deck.get('schema_version') not in ('1.0', '1.1', '1.2', '1.3', '1.4', '1.5', '1.6'): continue
            deck = {**deck, 'schema_version': '1.7', 'slides': [{**slide, 'source_chunk_ids': slide.get('source_chunk_ids', [])} for slide in deck['slides']]}
            updated = deck if table_name == 'projects' else {**value, 'compose': deck}
            connection.execute(table.update().where(table.c.id == row['id']).values({column_name: updated}))


def downgrade():
    raise RuntimeError('IR provenance migration is forward-only')
