"""Persist reviewed slide text; old presentations and runs are unchanged."""
from alembic import op
import sqlalchemy as sa

revision = '0010'
down_revision = '0009'
branch_labels = depends_on = None


def upgrade():
    op.add_column('projects', sa.Column('storyboard', sa.JSON(), nullable=True))


def downgrade():
    op.drop_column('projects', 'storyboard')
