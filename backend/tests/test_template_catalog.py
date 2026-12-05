import json
from io import BytesIO
from uuid import UUID, uuid4

import pytest
from PIL import Image
from pypdf import PdfReader

from app.backgrounds import background_css, tint_background
from app.core import ROOT
from app.db import DesignTemplate, Store
from app.providers.text import MockProvider
from app.schemas import AppliedTemplate, BackgroundStyle, Brief, Outline, OutlineSlide, TemplateSpec
from app.templates import compose_template
from app.catalog import catalog_rows
from app.renderers.engine import export_pdf, export_png
from conftest import wait_run


def catalog():
    return catalog_rows()


def test_catalog_is_categorized_and_every_layout_instantiates(client):
    rows = client.get('/api/templates').json()
    assert len(rows) == 40 and len({row['builtin_key'] for row in rows}) == 40
    assert {row['category'] for row in rows} == {'education', 'business', 'technology', 'creative', 'focus'}
    outline = Outline(slides=[OutlineSlide(title=f'Тестовый раздел {i}', purpose='Test', bullets=['Определите цель', 'Проверьте результат'], image_prompt='An editorial illustration') for i in range(3)])
    for row in catalog():
        spec = TemplateSpec.model_validate(row['spec'])
        images = all(any(block.slot == 'image' for block in layout.elements) for layout in (spec.cover, spec.content, spec.closing))
        brief = Brief(name='Catalog', topic='Create teaching slides', slide_count=3, style='template', template_id=UUID(row['id']), include_images=images)
        deck = compose_template(str(uuid4()), brief, outline, 'mock', '', AppliedTemplate(template_id=UUID(row['id']), name=row['name'], spec=spec))
        assert len(deck.slides) == 3 and deck.schema_version == '1.13'
        assert len(deck.slides[1].elements) >= 2
        assert len(background_css(deck.theme.background, deck.theme.background_style)) < 4000


def test_expansion_families_include_named_layouts_and_coordinated_variants():
    names = ['cover', 'split_media', 'cards', 'columns', 'statement', 'section', 'content', 'closing']
    for row in catalog():
        if row['builtin_key'] not in {'editorial_review', 'pitch_signal', 'workshop_canvas', 'technical_brief', 'creative_portfolio'}:
            continue
        spec = TemplateSpec.model_validate(row['spec'])
        assert spec.version == '2.0' and len(spec.variants) == 4
        assert set(spec.layouts) == {'split_media', 'cards', 'columns', 'statement', 'section'}
        assert spec.tokens.typography.heading_font != spec.tokens.typography.body_font
        outline = Outline(slides=[OutlineSlide(title=f'Пример: {name}', purpose='Catalog QA',
            bullets=['Короткий и понятный тезис'] if name in ('statement', 'section') else ['Первая мысль', 'Вторая мысль'],
            image_prompt='Editorial illustration') for name in names])
        brief = Brief(name=row['name'], topic='Catalog QA', slide_count=8, style='template', template_id=UUID(row['id']),
                      include_images=True, layout_choices={index + 1: name for index, name in enumerate(names)})
        deck = compose_template(str(uuid4()), brief, outline, 'manual', 'catalog',
                                AppliedTemplate(template_id=UUID(row['id']), name=row['name'], spec=spec))
        assert len(deck.slides) == 8
        assert deck.slides[1].elements[-1].kind == 'image'
        assert deck.generation['style_tokens']


def test_curated_order_is_shared_and_independent_of_category_edits(client, generated):
    rows=client.get('/api/templates').json()
    assert [r['catalog_collection'] for r in rows] == ['curated']*20+['recent']*5+['classic']*15
    old=next(r for r in rows if r['builtin_key']=='soft_corners')
    response=client.patch(f'/api/templates/{old["id"]}/category',json={'revision':old['revision'],'category':'personal'})
    assert response.status_code==200
    saved=client.post(f'/api/projects/{generated["id"]}/templates',json={'revision':generated['revision'],'presentation':generated['presentation'],
        'name':'Saved style remains available','content_slide_id':generated['presentation']['slides'][1]['id']})
    assert saved.status_code==201
    rows=client.get('/api/templates').json()
    assert [r['catalog_collection'] for r in rows] == ['curated']*20+['recent']*5+['personal']+['classic']*15
    assert rows[-15]['id']==old['id'] and rows[-15]['category']=='personal'


def test_curated_families_have_real_layouts_and_distinct_compositions(client):
    keys={r['builtin_key'] for r in client.get('/api/templates').json()[:20]}
    rows=[r for r in catalog() if r['builtin_key'] in keys]
    assert len(rows)==20
    signatures=set()
    for row in rows:
        spec=TemplateSpec.model_validate(row['spec'])
        assert spec.version=='2.0' and len(spec.variants)==4 and len(spec.layouts)==5
        assert spec.tokens.typography.heading_font!=spec.tokens.typography.body_font
        signatures.add(tuple((b.element.kind,b.element.x,b.element.y,b.element.width,b.element.height,b.element.radius) for b in spec.cover.elements))
        assert all(len(layout.elements)<=30 for layout in [spec.cover,spec.content,spec.closing,*spec.layouts.values()])
    assert len(signatures)>=10  # Detect a palette-only expansion.


def test_category_changes_are_revision_checked_and_leave_snapshot_unchanged(client, app, brief):
    row = next(row for row in client.get('/api/templates').json() if row['builtin_key'] == 'technical_grid')
    project = client.post('/api/projects', json={**brief, 'style': 'template', 'template_id': row['id']}).json()
    with app.state.store.session() as session:
        original = session.get(DesignTemplate, row['id']).spec
    assert client.patch(f'/api/templates/{row["id"]}/category', json={'revision': 99, 'category': 'education'}).status_code == 409
    assert client.patch(f'/api/templates/{row["id"]}/category', json={'revision': 1, 'category': 'unknown'}).status_code == 422
    moved = client.patch(f'/api/templates/{row["id"]}/category', json={'revision': row['revision'], 'category': 'education'})
    assert moved.status_code == 200 and moved.json()['revision'] == 2
    assert client.delete(f'/api/templates/{row["id"]}?revision=1').status_code == 409
    with app.state.store.session() as session:
        assert session.get(DesignTemplate, row['id']).spec == original
    # A project can use its original snapshot after the library record moves/deletes.
    assert client.delete(f'/api/templates/{row["id"]}?revision=2').status_code == 200
    client.post(f'/api/projects/{project["id"]}/generate')
    assert wait_run(client, project['id'])['status'] == 'completed'
    assert client.get(f'/api/projects/{project["id"]}').json()['presentation']['theme']['background_style']['pattern']['kind'] == 'grid'


def test_authored_dark_and_white_bases_survive_tint():
    dark = TemplateSpec.model_validate(next(row['spec'] for row in catalog() if row['builtin_key'] == 'dark_ai'))
    tinted = tint_background(dark.cover.background_style, '#FF99CC')
    assert tinted.layers[-1].stops[0].color == '#0D1625'
    assert tinted.layers[0].stops[0].color == '#FF99CC'
    spotlight = TemplateSpec.model_validate(next(row['spec'] for row in catalog() if row['builtin_key'] == 'spotlight'))
    tinted = tint_background(spotlight.theme.background_style, '#9955CC')
    assert tinted.layers[0].stops[0].color == '#FFFFFF'
    assert tinted.layers[0].stops[-1].color == '#9955CC'


@pytest.mark.parametrize('kind', ['grid', 'dots'])
def test_patterns_have_real_pixels_and_pdf(kind):
    style = BackgroundStyle.model_validate({'layers': [], 'pattern': {'kind': kind, 'color': '#000000', 'opacity': 1, 'spacing': 40, 'thickness': 2}})
    from app.presentation import compose
    deck = compose(str(uuid4()), Brief(name='Pattern', topic='Pattern test'), Outline(slides=[OutlineSlide(title='Test', purpose='Test', bullets=['Test'])]), 'mock', '')
    deck.theme.background = '#FFFFFF'; deck.theme.background_style = style
    image = Image.open(BytesIO(export_png(deck, 0))).convert('RGB')
    dark = image.getpixel((1, 10)) if kind == 'grid' else image.getpixel((20, 20))
    white = image.getpixel((10, 10))
    assert max(dark) < 80 and min(white) > 230
    assert len(PdfReader(BytesIO(export_pdf(deck))).pages) == 1
    for bad in ({'spacing': 0}, {'thickness': 100}, {'color': 'url(x)'}, {'opacity': float('nan')}):
        with pytest.raises(ValueError): BackgroundStyle.model_validate({'pattern': {**style.pattern.model_dump(), **bad}})


def test_save_style_in_selected_topic(client, generated):
    pid = generated['id']; deck = generated['presentation']
    result = client.post(f'/api/projects/{pid}/templates', json={'revision': generated['revision'], 'presentation': deck,
                          'name': 'Мой учебный стиль', 'category': 'education', 'content_slide_id': deck['slides'][1]['id']})
    assert result.status_code == 201 and result.json()['category'] == 'education' and result.json()['builtin_key'] is None
    assert client.get(f'/api/projects/{pid}').json()['presentation'] == deck


def test_catalog_is_seeded_once_and_does_not_consume_user_quota(client, app, generated):
    with app.state.store.session.begin() as session:
        source = session.get(DesignTemplate, next(row['id'] for row in catalog() if row['builtin_key'] == 'mesh_ai'))
        spec = source.spec
        session.delete(source)
    app.state.store.migrate()
    assert not any(row['builtin_key'] == 'mesh_ai' for row in client.get('/api/templates').json())
    with app.state.store.session.begin() as session:
        session.add_all([DesignTemplate(id=str(uuid4()), name=f'Saved {i}', spec=spec, fonts={}) for i in range(99)])
    body = {'revision': generated['revision'], 'presentation': generated['presentation'], 'name': 'Hundredth user style',
            'content_slide_id': generated['presentation']['slides'][1]['id']}
    assert client.post(f'/api/projects/{generated["id"]}/templates', json=body).status_code == 201
    assert client.post(f'/api/projects/{generated["id"]}/templates', json=body).status_code == 422


async def test_free_design_still_uses_parameters_without_needing_a_preset():
    from app.providers.requests import check_design, design_schema
    brief = Brief(name='Custom', topic='Create teaching slides', style='custom',
                  design_prompt='Свободный дизайн: два мягких градиента в углах. Без декоративных прямоугольников и фигур.')
    provider = MockProvider()
    plan = await provider.design(brief, await provider.outline(brief))
    check_design(brief, plan)
    assert plan.palette.background_style and len(plan.palette.background_style.layers) == 2
    assert all(not layout.decorations for layout in (plan.cover, plan.content, plan.closing))
    assert design_schema(brief)['$defs']['DesignLayout']['properties']['decorations']['maxItems'] == 0
