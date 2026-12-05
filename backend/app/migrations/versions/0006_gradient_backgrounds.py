"""Typed gradient backgrounds and an authored soft-corner library template."""
import json
from datetime import datetime, timezone
from pathlib import Path
from alembic import op
import sqlalchemy as sa

revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    for table_name, column_name in (('projects', 'presentation'), ('runs', 'artifacts')):
        table = sa.table(table_name, sa.column('id', sa.String()), sa.column(column_name, sa.JSON()))
        for row in connection.execute(sa.select(table)).mappings().all():
            value = row[column_name]
            deck = value.get('compose') if table_name == 'runs' and value else value
            if deck and deck.get('schema_version') in ('1.0', '1.1', '1.2', '1.3', '1.4'):
                upgraded = {**deck, 'schema_version': '1.5'}
                connection.execute(table.update().where(table.c.id == row['id']).values(**{
                    column_name: {**value, 'compose': upgraded} if table_name == 'runs' else upgraded}))
    templates = sa.table('design_templates', sa.column('id', sa.String()), sa.column('name', sa.String()),
                         sa.column('description', sa.String()), sa.column('spec', sa.JSON()), sa.column('fonts', sa.JSON()),
                         sa.column('revision', sa.Integer()), sa.column('created_at', sa.String()))
    if connection.scalar(sa.select(sa.func.count()).select_from(templates)) < 100:
        spec = json.loads((Path(__file__).parent.parent / 'data' / 'soft_corners.json').read_text(encoding='utf-8'))
        connection.execute(templates.insert().values(id='6bfdaec7-01e3-48ca-9af0-2688f11f657a', name='Мягкие углы',
            description='Два плавных радиальных градиента на белом фоне. Цвет можно выбрать перед использованием.',
            spec=spec, fonts={}, revision=1, created_at=datetime.now(timezone.utc).isoformat()))


def downgrade():
    raise RuntimeError('Restore a backup to preserve gradient backgrounds')
