"""Five original use-case template families; existing IR and snapshots are unchanged."""
import json
from datetime import datetime, timezone
from pathlib import Path

import sqlalchemy as sa
from alembic import op

revision = '0012'
down_revision = '0011'
branch_labels = depends_on = None


def upgrade():
    catalog = json.loads((Path(__file__).parent.parent / 'data' / 'template_catalog_expansion.json').read_text(encoding='utf-8'))
    templates = sa.table('design_templates', sa.column('id', sa.String()), sa.column('name', sa.String()),
        sa.column('description', sa.String()), sa.column('spec', sa.JSON()), sa.column('fonts', sa.JSON()),
        sa.column('revision', sa.Integer()), sa.column('created_at', sa.String()), sa.column('category', sa.String()),
        sa.column('builtin_key', sa.String()))
    for item in catalog:
        connection = op.get_bind()
        connection.execute(templates.insert().values(**item, fonts={}, revision=1,
            created_at=datetime.now(timezone.utc).isoformat()))


def downgrade():
    raise RuntimeError('Restore a backup to preserve the authored template catalog')
