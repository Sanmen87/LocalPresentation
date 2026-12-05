"""IR 1.15: additive native icons and artistic composition. Headers only."""
import sqlalchemy as sa
from alembic import op
revision='0020'
down_revision='0019'
branch_labels=depends_on=None

def upgrade():
    connection=op.get_bind()
    for name,column in (('projects','presentation'),('runs','artifacts')):
        table=sa.table(name,sa.column('id',sa.String()),sa.column(column,sa.JSON()))
        for row in connection.execute(sa.select(table)).mappings().all():
            value=row[column];deck=value if name=='projects' else (value or {}).get('compose')
            if not deck or deck.get('schema_version')=='1.15':continue
            updated={**deck,'schema_version':'1.15'}
            connection.execute(table.update().where(table.c.id==row['id']).values({column:updated if name=='projects' else {**value,'compose':updated}}))

def downgrade():raise RuntimeError('Restore a backup to preserve native icons and artistic grammar')
