"""Checkpointed image tasks and additive image-generation provenance in IR 1.9."""
import sqlalchemy as sa
from alembic import op

revision='0014'
down_revision='0013'
branch_labels=depends_on=None


def upgrade():
    op.create_table('image_tasks',sa.Column('id',sa.String(),primary_key=True),sa.Column('project_id',sa.String(),sa.ForeignKey('projects.id'),nullable=False),
        sa.Column('project_revision',sa.Integer(),nullable=False),sa.Column('status',sa.String(),nullable=False),sa.Column('stage',sa.String(),nullable=False),
        sa.Column('progress',sa.Integer(),nullable=False),sa.Column('provider',sa.String(),nullable=False),sa.Column('input',sa.JSON(),nullable=False),
        sa.Column('artifacts',sa.JSON(),nullable=False),sa.Column('result',sa.JSON(),nullable=True),sa.Column('error',sa.String(),nullable=True),
        sa.Column('sequence',sa.Integer(),nullable=False),sa.Column('attempts',sa.Integer(),nullable=False),sa.Column('created_at',sa.String(),nullable=False),sa.Column('updated_at',sa.String(),nullable=False))
    op.create_index('ix_image_tasks_project_id','image_tasks',['project_id'])
    connection=op.get_bind()
    for name,column in (('projects','presentation'),('runs','artifacts')):
        table=sa.table(name,sa.column('id',sa.String()),sa.column(column,sa.JSON()))
        for row in connection.execute(sa.select(table)).mappings().all():
            value=row[column];deck=value if name=='projects' else (value or {}).get('compose')
            if not deck or deck.get('schema_version') not in ('1.0','1.1','1.2','1.3','1.4','1.5','1.6','1.7','1.8'):continue
            updated={**deck,'schema_version':'1.9'}
            connection.execute(table.update().where(table.c.id==row['id']).values({column:updated if name=='projects' else {**value,'compose':updated}}))


def downgrade():raise RuntimeError('Restore a backup to preserve image provenance')
