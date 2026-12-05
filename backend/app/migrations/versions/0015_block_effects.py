"""Additive IR 1.10 effects/variant provenance; single-image jobs stay resumable."""
import sqlalchemy as sa
from alembic import op

revision='0015'
down_revision='0014'
branch_labels=depends_on=None


def upgrade():
    connection=op.get_bind()
    for name,column in (('projects','presentation'),('runs','artifacts')):
        table=sa.table(name,sa.column('id',sa.String()),sa.column(column,sa.JSON()))
        for row in connection.execute(sa.select(table)).mappings().all():
            value=row[column];deck=value if name=='projects' else (value or {}).get('compose')
            if not deck or deck.get('schema_version') not in ('1.0','1.1','1.2','1.3','1.4','1.5','1.6','1.7','1.8','1.9'):continue
            updated={**deck,'schema_version':'1.10'}
            connection.execute(table.update().where(table.c.id==row['id']).values({column:updated if name=='projects' else {**value,'compose':updated}}))


def downgrade():raise RuntimeError('Restore a backup to preserve block effects')
