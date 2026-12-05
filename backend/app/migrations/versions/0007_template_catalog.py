"""Themed template catalog and bounded grid/dot background patterns."""
import json
from datetime import datetime, timezone
from pathlib import Path
from alembic import op
import sqlalchemy as sa

revision = '0007'
down_revision = '0006'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('design_templates', sa.Column('category', sa.String(), nullable=False, server_default='personal'))
    op.add_column('design_templates', sa.Column('builtin_key', sa.String(), nullable=True))
    connection = op.get_bind()
    for table_name, column_name in (('projects', 'presentation'), ('runs', 'artifacts')):
        table = sa.table(table_name, sa.column('id', sa.String()), sa.column(column_name, sa.JSON()))
        for row in connection.execute(sa.select(table)).mappings().all():
            value = row[column_name]
            deck = value.get('compose') if table_name == 'runs' and value else value
            if deck and deck.get('schema_version') in ('1.0', '1.1', '1.2', '1.3', '1.4', '1.5'):
                upgraded = {**deck, 'schema_version': '1.6'}
                connection.execute(table.update().where(table.c.id == row['id']).values(**{
                    column_name: {**value, 'compose': upgraded} if table_name == 'runs' else upgraded}))
    templates = sa.table('design_templates', sa.column('id', sa.String()), sa.column('name', sa.String()),
        sa.column('description', sa.String()), sa.column('spec', sa.JSON()), sa.column('fonts', sa.JSON()),
        sa.column('revision', sa.Integer()), sa.column('created_at', sa.String()), sa.column('category', sa.String()), sa.column('builtin_key', sa.String()))
    catalog = json.loads((Path(__file__).parent.parent / 'data/template_catalog.json').read_text(encoding='utf-8'))
    for item in catalog:
        if item['builtin_key'] == 'soft_corners':
            # Keep the existing authored style and respect an earlier deletion.
            connection.execute(templates.update().where(templates.c.id == item['id']).values(category=item['category'], builtin_key=item['builtin_key']))
        else:
            connection.execute(templates.insert().values(**item, fonts={}, revision=1, created_at=datetime.now(timezone.utc).isoformat()))


def downgrade():
    raise RuntimeError('Restore a backup to preserve categorized styles and pattern backgrounds')
