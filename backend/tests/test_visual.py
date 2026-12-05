import json
from copy import deepcopy
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.db import Run
from app.providers.text import MockProvider
from app.renderers.engine import export_png, render_html
from app.schemas import Brief, Element, Outline, OutlineSlide, Presentation, Slide, Theme
from app.visual import VisualScene, check_scene, compose_scenes, connector_points
from conftest import wait_run


def approved(client, brief, titles=None):
    titles = titles or ['Подписка vs API', 'Принцип работы VPN', 'Способы оплаты', 'Критическая безопасность', 'Один тезис']
    p = client.post('/api/projects', json={**brief, 'slide_count': len(titles)}).json()
    outline = {'slides': [{'title': title, 'purpose': 'Проверенный материал', 'bullets': [f'Точный тезис {i + 1} для {title}', f'Второй тезис для {title}'] if title != 'Один тезис' else ['Утверждённая формулировка'], 'notes': '', 'image_prompt': 'Optional image'} for i, title in enumerate(titles)]}
    r = client.put(f'/api/projects/{p["id"]}/storyboard', json={'revision': p['revision'], 'outline': outline})
    assert r.status_code == 200, r.text
    p = r.json()
    r = client.post(f'/api/projects/{p["id"]}/storyboard/approve', json={'revision': p['revision'], 'outline': outline})
    assert r.status_code == 200
    return r.json()


def design(client, p, vision=False):
    r = client.post(f'/api/projects/{p["id"]}/design', json={'revision': p['revision'], 'design': {'style': 'editorial', 'semantic_design': True, 'vision_review': vision, 'include_images': True}})
    assert r.status_code == 202, r.text
    return wait_run(client, p['id'], timeout=90)


def test_visual_pipeline_preserves_approved_text_and_selects_meaning(client, app, brief):
    p = approved(client, brief); run = design(client, p, True)
    assert run['status'] == 'completed', run
    final = client.get(f'/api/projects/{p["id"]}').json()
    assert final['storyboard']['outline'] == p['storyboard']['outline']
    for slide, item in zip(final['presentation']['slides'], p['storyboard']['outline']['slides']):
        texts = [e['text'] for e in slide['elements'] if e['kind'] == 'text']
        assert texts.count(item['title']) == 1
        for bullet in item['bullets']: assert '\n'.join(texts).count(bullet) == 1
        assert not any(e['kind'] == 'image' for e in slide['elements'])
    report = client.get(f'/api/runs/{run["id"]}/visual').json()
    assert [s['kind'] for s in report['scenes']] == ['comparison', 'process', 'cards', 'callout', 'text']
    assert report['qa']['mock'] and report['qa']['vision_enabled'] and len(report['qa']['slides']) == 5
    assert not report['qa']['overflows']
    assert final['presentation']['schema_version'] == '1.15'
    assert client.get(f'/api/runs/{uuid4()}/visual').status_code == 404


def test_scene_resume_reuses_successful_local_calls(client, app, brief):
    p = approved(client, brief); seen = []
    class FailOnce(MockProvider):
        failed = False
        async def planning(self, task, messages, *args, **kwargs):
            payload = json.loads(messages[-1]['content']); seen.append(payload)
            assert task == 'visual' and 'source_text' not in payload and 'topic' not in payload
            node_schema = kwargs['json_schema']['$defs']['VisualNode']
            assert 'bullet_indices' in node_schema['required']
            assert node_schema['properties']['bullet_indices']['items']['enum'] == payload['required_bullet_indices']
            if payload['position'] == 3 and not self.failed:
                self.failed = True; raise ValueError('Interrupted scene request')
            return await super().planning(task, messages, *args, **kwargs)
    provider = FailOnce(); app.state.pipeline.registry.get = lambda *a: provider
    run = design(client, p)
    assert run['status'] == 'failed' and run['stage'] == 'visual'
    assert client.get(f'/api/projects/{p["id"]}').json()['presentation'] is None
    with app.state.store.session() as session: assert len(session.get(Run, run['id']).artifacts['visual_partial']) == 2
    assert client.post(f'/api/runs/{run["id"]}/resume').status_code == 202
    assert wait_run(client, p['id'], 90)['status'] == 'completed'
    assert [v['position'] for v in seen] == [1, 2, 3, 3, 4, 5]
    assert all(v['approved_slide']['title'] != seen[0]['approved_slide']['title'] for v in seen[1:])


def test_scene_validation_rejects_missing_bullets_and_invalid_graph():
    item = OutlineSlide(title='Сравнение', purpose='Проверка', bullets=['A', 'B'])
    scene = VisualScene(kind='comparison', reason='Два варианта', nodes=[{'label': 'A', 'bullet_indices': [0]}, {'label': 'B', 'bullet_indices': [0]}])
    with pytest.raises(ValueError, match='exactly once'): check_scene(scene, item, False)
    with pytest.raises(ValidationError, match='connection'):
        VisualScene(kind='process', reason='Связь', nodes=[{'label': 'A'}, {'label': 'B'}], edges=[{'source': 0, 'target': 0}])
    with pytest.raises(ValidationError, match='connected'):
        VisualScene(kind='process', reason='Связь', nodes=[{'label': 'A'}, {'label': 'B'}, {'label': 'C'}], edges=[{'source': 0, 'target': 1}])
    # Local models may populate irrelevant scene fields. Callout/text render all
    # original bullets themselves; ignoring supplemental nodes loses no text.
    scene = VisualScene(kind='callout', reason='Главный тезис', nodes=[{'label': 'A', 'bullet_indices': [0]}])
    assert scene.nodes == [] and scene.edges == []
    check_scene(scene, item, False)


def test_vision_resume_keeps_completed_image_reviews_and_exposes_warnings(client, app, brief):
    from app.visual import VisualReview
    p = approved(client, brief, ['Один тезис', 'Второй текст']); seen = []
    class Vision(MockProvider):
        failed = False
        async def review_slide(self, data, mime, payload):
            title = payload['approved_slide']['title']; seen.append(title)
            assert data.startswith(b'\xff\xd8') and mime == 'image/jpeg'
            if title == 'Второй текст' and not self.failed:
                self.failed = True; raise ValueError('Interrupted vision')
            return VisualReview(issues=[{'severity': 'warning', 'kind': 'hierarchy', 'description': 'Проверьте иерархию'}], summary='Требуется просмотр')
    provider = Vision(); app.state.pipeline.registry.get = lambda *a: provider
    run = design(client, p, True)
    assert run['status'] == 'failed' and run['stage'] == 'qa'
    with app.state.store.session() as session:
        artifacts = session.get(Run, run['id']).artifacts
        assert len(artifacts['qa_partial']['slides']) == 1 and 'compose' in artifacts
    assert client.get(f'/api/runs/{run["id"]}/visual').json()['qa'] is None
    assert client.post(f'/api/runs/{run["id"]}/resume').status_code == 202
    assert wait_run(client, p['id'], 90)['status'] == 'completed'
    report = client.get(f'/api/runs/{run["id"]}/visual').json()
    assert report['qa']['needs_review'] and len(report['qa']['slides']) == 2
    assert seen == ['Один тезис', 'Второй текст', 'Второй текст']


def graph():
    a = Element(kind='shape', x=100, y=250, width=200, height=100)
    b = Element(kind='shape', x=600, y=250, width=200, height=100)
    edge = Element(kind='connector', x=0, y=0, width=1280, height=720, connector_from=a.id, connector_to=b.id, color='#FF0000')
    return a, b, edge


def test_connector_integrity_following_and_safe_export():
    a, b, edge = graph()
    assert connector_points(edge, [a, b]) == '300.0,300.0 450.0,300.0 450.0,300.0 600.0,300.0'
    b.y = 400
    assert '450.0,450.0' in connector_points(edge, [a, b])
    with pytest.raises(ValidationError, match='this slide'):
        Slide(title='Broken', layout='custom', elements=[a, edge])
    title = Element(kind='text', role='title', text='<script>alert(1)</script>', x=64, y=40, width=1100, height=100)
    deck = Presentation(project_id=uuid4(), title='Diagram', theme=Theme(), slides=[Slide(title='Diagram', layout='custom', elements=[a, b, edge, title])])
    html = render_html(deck)
    assert '<polyline' in html and f'arrow-{edge.id}' in html and '&lt;script&gt;' in html
    assert '<script>' not in html
    png = export_png(deck, 0)
    from io import BytesIO
    from PIL import Image
    image = Image.open(BytesIO(png)).convert('RGB')
    assert image.getpixel((450, 370))[0] > 230  # actual SVG edge rasterized in Chromium


def test_saved_diagram_template_remaps_endpoints(client, brief):
    p = approved(client, brief, ['Принцип работы VPN'])
    assert design(client, p)['status'] == 'completed'
    p = client.get(f'/api/projects/{p["id"]}').json()
    r = client.post(f'/api/projects/{p["id"]}/templates', json={'revision': p['revision'], 'presentation': p['presentation'], 'name': 'Graph template', 'content_slide_id': p['presentation']['slides'][0]['id']})
    assert r.status_code == 201, r.text
    template = r.json()
    r = client.post(f'/api/templates/{template["id"]}/preview', json={'design': {'style': 'template', 'template_id': template['id']}})
    assert r.status_code == 200, r.text
    deck = Presentation.model_validate(r.json())
    for slide in deck.slides:
        ids = {e.id for e in slide.elements}
        for e in slide.elements:
            if e.kind == 'connector': assert e.connector_from in ids and e.connector_to in ids
