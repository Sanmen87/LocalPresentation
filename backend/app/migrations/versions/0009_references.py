"""Project documents, reference analyses and versioned style profiles."""
from alembic import op
import sqlalchemy as sa

revision = '0009'
down_revision = '0008'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('projects', sa.Column('style_profile', sa.JSON(), nullable=True))
    op.create_table('project_files', sa.Column('id', sa.String(), primary_key=True),
        sa.Column('project_id', sa.String(), sa.ForeignKey('projects.id'), nullable=False),
        sa.Column('name', sa.String(), nullable=False), sa.Column('role', sa.String(), nullable=False),
        sa.Column('media_type', sa.String(), nullable=False), sa.Column('original', sa.LargeBinary(), nullable=False),
        sa.Column('byte_size', sa.Integer(), nullable=False), sa.Column('sha256', sa.String(), nullable=False),
        sa.Column('extracted', sa.JSON(), nullable=False), sa.Column('settings', sa.JSON(), nullable=False),
        sa.Column('analysis', sa.JSON(), nullable=True), sa.Column('created_at', sa.String(), nullable=False))
    op.create_index('ix_project_files_project_id', 'project_files', ['project_id'])
    op.create_table('pending_file_purges', sa.Column('id', sa.String(), primary_key=True), sa.Column('project_id', sa.String(), nullable=False))


def downgrade():
    raise RuntimeError('Reference storage migration is forward-only')
