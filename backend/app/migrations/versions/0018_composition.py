"""IR 1.13: native composition/group metadata; legacy scene contracts unchanged."""
import sqlalchemy as sa
from alembic import op
revision='0018'
down_revision='0017'
branch_labels=depends_on=None


def upgrade():
    connection=op.get_bind()
    for name,column in (('projects','presentation'),('runs','artifacts')):
        table=sa.table(name,sa.column('id',sa.String()),sa.column(column,sa.JSON()))
        for row in connection.execute(sa.select(table)).mappings().all():
            value=row[column];deck=value if name=='projects' else (value or {}).get('compose')
            if not deck or deck.get('schema_version')=='1.13':continue
            updated={**deck,'schema_version':'1.13'}
            connection.execute(table.update().where(table.c.id==row['id']).values({column:updated if name=='projects' else {**value,'compose':updated}}))


def downgrade():
    raise RuntimeError('Restore a backup to preserve composition/group metadata')
