"""Twenty original curated families. Existing library rows/projects are untouched."""
import json
from datetime import datetime, timezone
from pathlib import Path

import sqlalchemy as sa
from alembic import op

revision = '0013'
down_revision = '0012'
branch_labels = depends_on = None


def upgrade():
    rows = json.loads((Path(__file__).parent.parent / 'data/template_catalog_curated.json').read_text(encoding='utf-8'))
    table = sa.table('design_templates', sa.column('id', sa.String()), sa.column('name', sa.String()),
        sa.column('description', sa.String()), sa.column('spec', sa.JSON()), sa.column('fonts', sa.JSON()),
        sa.column('revision', sa.Integer()), sa.column('created_at', sa.String()), sa.column('category', sa.String()), sa.column('builtin_key', sa.String()))
    connection = op.get_bind()
    for row in rows:
        connection.execute(table.insert().values(**row, fonts={}, revision=1, created_at=datetime.now(timezone.utc).isoformat()))


def downgrade():
    raise RuntimeError('Restore a backup to preserve user edits to the catalog')
