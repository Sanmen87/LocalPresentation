import json
from copy import deepcopy
from uuid import uuid4

import pytest
from app.db import DesignTemplate, Project, Run
from app.providers.text import MockProvider
from app.schemas import Brief, OutlineSlide, Presentation, TemplateSpec
from app.themes import all_layouts, choose_layout, selected_spec
from app.templates import template_spec
from conftest import wait_run


def text_project(client, brief):
    project = client.post('/api/projects', json={**brief, 'slide_count': 3, 'source_text': 'Слайд 1. Доступ\nИспользуйте локальную модель.\n\nСлайд 2. Проверка\nПроверьте факты.\n\nСлайд 3. Практика\nДомашнее задание: подготовьте пример.'}).json()
    response = client.post(f'/api/projects/{project["id"]}/storyboard/generate', json={'revision': project['revision']})
    assert response.status_code == 202, response.text
    assert wait_run(client, project['id'])['status'] == 'completed'
    return client.get(f'/api/projects/{project["id"]}').json()


def test_text_generation_stops_before_design_and_preserves_existing_deck(client, app, generated):
    pid = generated['id']; original = generated['presentation']
    class TextOnly(MockProvider):
        async def design(self, *args, **kwargs): raise AssertionError('Design must wait for approval')
    app.state.pipeline.registry.get = lambda *args: TextOnly()
    assert client.post(f'/api/projects/{pid}/storyboard/generate', json={'revision': generated['revision']}).status_code == 202
    run = wait_run(client, pid); assert run['status'] == 'completed' and run['workflow'] == 'text'
    saved = client.get(f'/api/projects/{pid}').json()
    assert saved['presentation'] == original and saved['storyboard']['status'] == 'draft'
    with app.state.store.session() as session:
        assert not {'compose', 'design', 'render'} & session.get(Run, run['id']).artifacts.keys()
    assert json.loads((app.state.store.project_dir(pid) / 'storyboard.json').read_text(encoding='utf-8')) == saved['storyboard']


def test_approval_and_design_reuse_exact_edited_text_without_content_calls(client, app, brief):
    project = text_project(client, brief); pid = project['id']
    row = next(r for r in client.get('/api/templates').json() if r['builtin_key'] == 'soft_corners')
    design = {'style': 'template', 'template_id': row['id'], 'template_variant': 'night', 'heading_font': 'Georgia', 'body_font': 'Verdana', 'include_images': False, 'layout_choices': {'2': 'cards'}}
    assert client.post(f'/api/projects/{pid}/design', json={'revision': project['revision'], 'design': design}).status_code == 409
    outline = deepcopy(project['storyboard']['outline']); outline['slides'][1]['title'] = 'Точное ручное название'; outline['slides'][1]['bullets'] = ['Точный ручной тезис']
    response = client.put(f'/api/projects/{pid}/storyboard', json={'revision': project['revision'], 'outline': outline}); assert response.status_code == 200
    saved = response.json()
    assert client.post(f'/api/projects/{pid}/storyboard/approve', json={'revision': project['revision'], 'outline': outline}).status_code == 409
    approved = client.post(f'/api/projects/{pid}/storyboard/approve', json={'revision': saved['revision'], 'outline': outline}).json()
    class NoContent(MockProvider):
        async def outline(self, *args, **kwargs): raise AssertionError('Approved text must never regenerate')
        async def planning(self, *args, **kwargs): raise AssertionError('Approved plan must never regenerate')
    app.state.pipeline.registry.get = lambda *args: NoContent()
    response = client.post(f'/api/projects/{pid}/design', json={'revision': approved['revision'], 'design': design}); assert response.status_code == 202, response.text
    run = wait_run(client, pid); assert run['status'] == 'completed', run
    final = client.get(f'/api/projects/{pid}').json(); deck = final['presentation']
    assert final['storyboard']['outline'] == outline and final['storyboard']['status'] == 'designed'
    assert deck['slides'][1]['title'] == outline['slides'][1]['title']
    assert [e['text'] for e in deck['slides'][1]['elements'] if e['role'] == 'body' and e['kind'] == 'text'] == ['Точный ручной тезис']
    assert deck['theme']['background'] == '#152332' and deck['theme']['font'] == 'Verdana'
    assert all(e['font_family'] == 'Georgia' for s in deck['slides'] for e in s['elements'] if e['role'] == 'title')
    assert deck['generation']['content_run_id'] == project['storyboard']['source_run_id'] and deck['slides'][1]['source_chunk_ids']
    assert deck['generation']['provider'] == 'mock'
    saved_style = client.post(f'/api/projects/{pid}/templates', json={'revision': final['revision'], 'presentation': deck,
        'name': 'Reusable v2 family', 'content_slide_id': deck['slides'][1]['id']})
    assert saved_style.status_code == 201, saved_style.text
    style = saved_style.json()
    assert len(style['layouts']) == 8 and len(style['variants']) == 4
    assert client.delete(f'/api/templates/{row["id"]}?revision={row["revision"]}').status_code == 200
    response = client.post(f'/api/projects/{pid}/design', json={'revision': final['revision'], 'design': {**design, 'template_id': style['id'], 'template_variant': 'ocean'}})
    assert response.status_code == 202, response.text
    assert wait_run(client, pid)['status'] == 'completed'
    reused = client.get(f'/api/projects/{pid}').json()['presentation']
    assert reused['theme']['background'] == '#F4F8FC' and reused['slides'][1]['title'] == 'Точное ручное название'


def test_text_rewrite_uses_only_local_source_and_requires_explicit_save(client, app, brief):
    project = text_project(client, brief); pid = project['id']; captured = []
    class Recording(MockProvider):
        async def regenerate(self, payload, instruction, schema, validate):
            captured.append(payload)
            return await super().regenerate(payload, instruction, schema, validate)
    app.state.pipeline.registry.get = lambda *args: Recording()
    response = client.post(f'/api/projects/{pid}/storyboard/rewrite', json={'revision': project['revision'], 'outline': project['storyboard']['outline'], 'position': 2, 'instruction': 'Сократи объяснение'})
    assert response.status_code == 200, response.text
    assert response.json()['mock'] and response.json()['slide']['title'].startswith('MOCK')
    payload = captured[0]
    assert payload['position'] == 2 and len(payload['neighbors']) == 2
    assert 'Домашнее задание' not in json.dumps(payload, ensure_ascii=False)
    assert [e['id'] for e in payload['evidence']] == ['p0002']
    assert client.get(f'/api/projects/{pid}').json() == project
    assert client.post(f'/api/projects/{pid}/storyboard/rewrite', json={'revision': project['revision'], 'outline': project['storyboard']['outline'], 'position': 100, 'instruction': 'Сократи'}).status_code == 422


def test_review_changes_invalidate_approval_and_active_runs_reject_edits(client, app, brief):
    project = text_project(client, brief); pid = project['id']; body = {'revision': project['revision'], 'outline': project['storyboard']['outline']}
    approved = client.post(f'/api/projects/{pid}/storyboard/approve', json=body).json()
    changed = client.put(f'/api/projects/{pid}/brief', json={**approved['brief'], 'revision': approved['revision'], 'audience': 'Новая аудитория'}).json()
    assert changed['storyboard']['status'] == 'draft'
    with app.state.store.session.begin() as session:
        run = Run(project_id=pid, input=changed['brief'], provider='mock', model='', status='running'); session.add(run); session.flush(); rid = run.id
    assert client.put(f'/api/projects/{pid}/storyboard', json={**body, 'revision': changed['revision']}).status_code == 409
    with app.state.store.session.begin() as session: session.get(Run, rid).status = 'cancelled'


def test_real_template_previews_and_manifest_have_tokens_variants_and_layouts(client):
    row = client.get('/api/templates').json()[0]
    assert row['version'] == '2.0' and len(row['variants']) == 4 and len(row['layouts']) == 8
    response = client.post(f'/api/templates/{row["id"]}/preview', json={'design': {'template_variant': 'forest'}})
    assert response.status_code == 200, response.text
    deck = Presentation.model_validate(response.json())
    assert len(deck.slides) == 5 and deck.theme.background == '#F6F7F1'
    assert any(e.kind == 'image' for e in deck.slides[2].elements)
    assert len([e for e in deck.slides[1].elements if e.kind == 'shape']) >= 3
    manifest = client.get(f'/api/templates/{row["id"]}/manifest').json()
    assert manifest['template_version'] == '2.0' and manifest['tokens']['typography']['heading_font']
    assert client.post(f'/api/templates/{row["id"]}/preview', json={'design': {'template_variant': 'not-present'}}).status_code == 422


def test_restyle_preserves_text_geometry_assets_and_manual_values(client, app, generated):
    pid = generated['id']; deck = deepcopy(generated['presentation'])
    deck['generation']['typography_scale'] = 'Infinity'
    custom = next(e for e in deck['slides'][0]['elements'] if e['role'] == 'body' and e['kind'] == 'text')
    custom.update(color='#B1009D', font_family='Courier New', font_size=31)
    deck['slides'][1]['background_style'] = {'layers': [], 'pattern': {'kind': 'dots', 'color': '#9988AA', 'opacity': .1, 'spacing': 40, 'thickness': 1}}
    row = client.get('/api/templates').json()[0]
    response = client.post(f'/api/projects/{pid}/style-preview', json={'revision': generated['revision'], 'presentation': deck, 'design': {'style': 'template', 'template_id': row['id'], 'template_variant': 'night'}})
    assert response.status_code == 200, response.text
    styled = response.json()
    assert styled['theme']['background'] == '#152332' and styled['generation']['restyle_template_id'] == row['id']
    assert styled['slides'][1]['background_style'] == deck['slides'][1]['background_style']
    for before, after in zip(deck['slides'], styled['slides']):
        assert before['id'] == after['id'] and before['notes'] == after['notes']
        for a, b in zip(before['elements'], after['elements']):
            assert {k: a.get(k) for k in ('id', 'text', 'x', 'y', 'width', 'height', 'asset_id', 'image_prompt')} == {k: b.get(k) for k in ('id', 'text', 'x', 'y', 'width', 'height', 'asset_id', 'image_prompt')}
    after_custom = next(e for e in styled['slides'][0]['elements'] if e['id'] == custom['id'])
    assert all(after_custom[k] == custom[k] for k in ('color', 'font_family', 'font_size'))
    assert client.get(f'/api/projects/{pid}').json()['presentation'] == generated['presentation']
    assert client.put(f'/api/projects/{pid}/presentation', json={'revision': generated['revision'], 'presentation': styled}).status_code == 200
    assert client.post(f'/api/projects/{pid}/style-preview', json={'revision': generated['revision'], 'presentation': styled, 'design': {'template_id': row['id']}}).status_code == 409


def test_layout_rules_and_snapshot_are_deterministic(client, app):
    row = client.get('/api/templates').json()[0]
    with app.state.store.session() as session: spec = template_spec(session.get(DesignTemplate, row['id']))
    original = spec.model_dump(mode='json')
    assert client.patch(f'/api/templates/{row["id"]}/category', json={'revision': row['revision'], 'category': 'personal'}).status_code == 200
    after_move = next(r for r in client.get('/api/templates').json() if r['id'] == row['id'])
    assert after_move['tokens'] == row['tokens'] and after_move['layouts'] == row['layouts']
    for bullets, image, include, expected in ((['One', 'Two', 'Three'], '', False, 'cards'), (['One', 'Two'], '', False, 'columns'), (['One'], '', False, 'statement'), (['One'], 'An illustration', True, 'split_media')):
        item = OutlineSlide(title='Topic', purpose='Test', bullets=bullets, image_prompt=image)
        assert choose_layout(spec, item, 1, 4, include, {})[0] == expected
    variant = selected_spec(spec, Brief(name='Test', topic='Test theme', template_variant='night'))
    assert variant.theme.background != spec.theme.background and spec.model_dump(mode='json') == original


def test_unknown_layout_and_bad_design_do_not_change_project(client, brief):
    project = text_project(client, brief); pid = project['id']
    approved = client.post(f'/api/projects/{pid}/storyboard/approve', json={'revision': project['revision'], 'outline': project['storyboard']['outline']}).json()
    row = client.get('/api/templates').json()[0]
    response = client.post(f'/api/projects/{pid}/design', json={'revision': approved['revision'], 'design': {'style': 'template', 'template_id': row['id'], 'layout_choices': {'100': 'cards'}}})
    assert response.status_code == 409
    assert client.get(f'/api/projects/{pid}').json() == approved
    assert client.post(f'/api/projects/{pid}/design', json={'revision': approved['revision'], 'design': {'style': 'custom', 'design_prompt': 'x'}}).status_code == 422


def test_preset_gallery_previews_use_the_real_compiler_without_projects_or_inference(client):
    original = client.get('/api/projects').json()
    for preset in ('editorial', 'midnight', 'botanical'):
        response = client.post(f'/api/design-presets/{preset}/preview', json={'design': {'heading_font': 'Georgia', 'body_font': 'Verdana', 'include_images': False}})
        assert response.status_code == 200, response.text
        deck = Presentation.model_validate(response.json())
        assert len(deck.slides) == 5 and deck.theme.font == 'Verdana' and deck.generation['provider'] == 'manual'
        assert all(e.font_family == 'Georgia' for s in deck.slides for e in s.elements if e.role == 'title')
    assert client.post('/api/design-presets/not-installed/preview', json={}).status_code == 422
    assert client.get('/api/projects').json() == original
