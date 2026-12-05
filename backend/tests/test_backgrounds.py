import json
from io import BytesIO
from pathlib import Path
from uuid import uuid4

import pytest
from PIL import Image
from pypdf import PdfReader
from pydantic import ValidationError

from app.backgrounds import background_css, slide_background
from app.core import ROOT
from app.db import DesignTemplate, Store
from app.renderers.engine import export_pdf, export_png, render_html
from app.schemas import BackgroundStyle, Brief, Presentation, TemplateSpec
from conftest import wait_run

BUILTIN = '6bfdaec7-01e3-48ca-9af0-2688f11f657a'


def reference():
    return TemplateSpec.model_validate(json.loads((ROOT / 'backend/app/migrations/data/soft_corners.json').read_text(encoding='utf-8'))).model_dump(mode='json')


def test_typed_gradient_rejects_css_and_invalid_geometry():
    style = reference()['theme']['background_style']
    assert 'radial-gradient(circle at 0% 0%,rgba(165,215,245,0.95) 0%' in background_css('#FFFFFF', style)
    for bad in ({'kind': 'url(http://example.com)'}, {'center_x': float('nan')}, {'spread': 100000},
                {'stops': [{'color': 'red; background:url(x)', 'offset': 0}, {'color': '#FFFFFF', 'offset': 100}]},
                {'stops': [{'color': '#FFFFFF', 'offset': 80}, {'color': '#FFFFFF', 'offset': 20}]}):
        candidate = {**style['layers'][0], **bad}
        with pytest.raises(ValidationError): BackgroundStyle.model_validate({'layers': [candidate]})
    with pytest.raises(ValidationError): BackgroundStyle.model_validate({'layers': style['layers'] * 3})


def test_seeded_gradient_template_tint_is_snapshot_safe(client, app, brief):
    templates = client.get('/api/templates').json()
    builtin = next(row for row in templates if row['id'] == BUILTIN)
    assert len(builtin['preview_style']['layers']) == 2
    original = client.post('/api/projects', json={**brief, 'style': 'template', 'template_id': BUILTIN,
                            'template_tint': '#9955CC', 'include_images': True, 'slide_count': 3}).json()
    pid = original['id']; client.post(f'/api/projects/{pid}/generate')
    assert wait_run(client, pid)['status'] == 'completed'
    project = client.get(f'/api/projects/{pid}').json(); deck = project['presentation']
    assert all(stop['color'] == '#9955CC' for layer in deck['theme']['background_style']['layers'] for stop in layer['stops'])
    assert not any(el['kind'] == 'shape' for slide in deck['slides'] for el in slide['elements'])
    with app.state.store.session() as session:
        assert BackgroundStyle.model_validate(session.get(DesignTemplate, BUILTIN).spec['theme']['background_style']).model_dump(mode='json') == reference()['theme']['background_style']
    # Clearing a tint restores the original immutable snapshot, not a tinted copy.
    response = client.put(f'/api/projects/{pid}/brief', json={**project['brief'], 'template_tint': None, 'revision': project['revision']})
    assert response.status_code == 200
    client.post(f'/api/projects/{pid}/generate'); assert wait_run(client, pid)['status'] == 'completed'
    assert client.get(f'/api/projects/{pid}').json()['presentation']['theme']['background_style'] == reference()['theme']['background_style']


def test_gradient_override_library_roundtrip_and_revision_guards(client, brief):
    project = client.post('/api/projects', json={**brief, 'style': 'template', 'template_id': BUILTIN, 'slide_count': 3}).json()
    pid = project['id']; client.post(f'/api/projects/{pid}/generate'); assert wait_run(client, pid)['status'] == 'completed'
    project = client.get(f'/api/projects/{pid}').json(); deck = project['presentation']
    style = reference()['theme']['background_style']
    style['layers'][0]['stops'][0]['color'] = '#FF5522'
    deck['slides'][0].update(background='#FFFFFF', background_style=style)
    saved = client.put(f'/api/projects/{pid}/presentation', json={'revision': project['revision'], 'presentation': deck})
    assert saved.status_code == 200
    assert client.put(f'/api/projects/{pid}/presentation', json={'revision': project['revision'], 'presentation': deck}).status_code == 409
    row = client.post(f'/api/projects/{pid}/templates', json={'revision': saved.json()['revision'], 'presentation': deck,
                       'name': 'Gradient variation', 'description': '', 'content_slide_id': deck['slides'][1]['id']})
    assert row.status_code == 201, row.text
    assert row.json()['preview_style'] == style
    new = client.post('/api/projects', json={**brief, 'style': 'template', 'template_id': row.json()['id'], 'slide_count': 3}).json()
    assert client.delete(f'/api/templates/{row.json()["id"]}?revision=1').status_code == 200
    client.post(f'/api/projects/{new["id"]}/generate'); assert wait_run(client, new['id'])['status'] == 'completed'
    assert client.get(f'/api/projects/{new["id"]}').json()['presentation']['slides'][0]['background_style'] == style


def test_gradient_has_real_pixels_and_pdf_export(client, brief):
    project = client.post('/api/projects', json={**brief, 'style': 'template', 'template_id': BUILTIN, 'slide_count': 1}).json()
    pid = project['id']; client.post(f'/api/projects/{pid}/generate'); assert wait_run(client, pid)['status'] == 'completed'
    deck = Presentation.model_validate(client.get(f'/api/projects/{pid}').json()['presentation'])
    # Remove opaque content from the sampled area without altering the background.
    deck.slides[0].elements = [deck.slides[0].elements[0]]
    image = Image.open(BytesIO(export_png(deck, 0))).convert('RGB')
    corner, center, opposite = image.getpixel((1, 1)), image.getpixel((640, 360)), image.getpixel((1278, 718))
    assert corner[2] > corner[0] + 30 and opposite[2] > opposite[0] + 30
    assert center[0] > corner[0] + 30
    html = render_html(deck); assert html.count('radial-gradient(') == 2 and 'rgba(165,215,245,0.95)' in html
    assert len(PdfReader(BytesIO(export_pdf(deck))).pages) == 1
    slide = deck.slides[0]
    slide.background = '#FF0000'; assert slide_background(slide, deck.theme) == '#FF0000'
    slide.background = None; assert 'radial-gradient' in slide_background(slide, deck.theme)


def test_old_ir_and_gradient_seed_are_compatible():
    from app.providers.text import MockProvider
    from app.presentation import compose
    from app.schemas import Outline, OutlineSlide
    deck = compose(str(uuid4()), Brief(name='Old', topic='Old presentation'), Outline(slides=[OutlineSlide(title='Old', purpose='Test', bullets=['Test'])]), 'mock', '')
    raw = deck.model_dump(mode='json'); raw['schema_version'] = '1.4'
    restored = Presentation.model_validate(raw)
    assert restored.schema_version == '1.12' and restored.theme.background_style is None
    TemplateSpec.model_validate(reference())


@pytest.mark.parametrize('description,required', [('Два мягких градиента в углах', True), ('Однотонный фон без градиентов', False)])
def test_gradient_design_contract_matches_request(description, required):
    from app.providers.requests import design_schema
    brief = Brief(name='Design', topic='Create teaching slides', design_prompt=description)
    schema = design_schema(brief)
    palette = schema['$defs']['DesignPalette']
    assert palette['properties']['background_style'] == {'$ref': '#/$defs/BackgroundStyle'}
    assert 'background_style' in palette['required']
    assert schema['$defs']['BackgroundStyle']['properties']['layers'].get('minItems', 0) == int(required)
    assert {'center_x', 'center_y', 'angle', 'spread'} <= set(schema['$defs']['GradientLayer']['required'])
    assert 'opacity' in schema['$defs']['GradientStop']['required']
