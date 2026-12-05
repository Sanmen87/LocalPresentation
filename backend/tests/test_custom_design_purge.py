import asyncio
import json
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import select

from app.db import FontAsset, ImageAsset, PendingPurge, Project, Run, Store
from app.main import create_app
from app.pipeline import Pipeline
from app.presentation import compose
from app.providers.lmstudio import LMStudioProvider
from app.providers.requests import check_design
from app.providers.text import MockProvider
from app.schemas import Brief, DesignPlan, Element, ImagePromptRequest, Outline
from conftest import wait_run
from test_images import upload
from test_trash_fonts import upload_font


def test_permanent_delete_requires_trash_revision_and_removes_owned_files(client, app, generated, brief):
    image = upload(client, generated)
    font = upload_font(client, generated).json()
    other = client.post('/api/projects', json=brief).json()
    pid = generated['id']; folder = app.state.store.project_dir(pid)
    other_folder = app.state.store.project_dir(other['id'])
    url = f'/api/projects/{pid}/permanent'
    assert client.delete(url + f'?revision={generated["revision"]}').status_code == 409
    trashed = client.delete(f'/api/projects/{pid}?revision={generated["revision"]}').json()
    assert client.delete(url + f'?revision={generated["revision"]}').status_code == 409
    response = client.delete(url + f'?revision={trashed["revision"]}')
    assert response.status_code == 200 and response.json()['files_removed']
    assert not folder.exists() and other_folder.exists()
    assert not client.get('/api/projects?trashed=true').json()
    assert client.get(f'/api/projects/{other["id"]}').status_code == 200
    assert client.post(f'/api/projects/{pid}/restore?revision={trashed["revision"]}').status_code == 404
    with app.state.store.session() as session:
        for model, key in ((Project, pid), (ImageAsset, image['id']), (FontAsset, font['id']), (PendingPurge, pid)):
            assert session.get(model, key) is None
        assert not list(session.scalars(select(Run).where(Run.project_id == pid)))


def test_failed_cleanup_retries_on_startup(client, app, generated, settings, monkeypatch):
    import shutil
    original = shutil.rmtree
    pid = generated['id']; folder = app.state.store.project_dir(pid)
    trashed = client.delete(f'/api/projects/{pid}?revision={generated["revision"]}').json()
    def locked(*args, **kwargs):
        raise PermissionError('Intentional locked file')
    monkeypatch.setattr(shutil, 'rmtree', locked)
    response = client.delete(f'/api/projects/{pid}/permanent?revision={trashed["revision"]}')
    assert response.status_code == 202 and response.json()['cleanup_pending']
    assert folder.exists()
    with app.state.store.session() as session:
        assert session.get(Project, pid) is None and session.get(PendingPurge, pid)
    monkeypatch.setattr(shutil, 'rmtree', original)
    with TestClient(create_app(settings)) as restarted:
        assert restarted.get('/api/projects?trashed=true').json() == []
    assert not folder.exists()
    with app.state.store.session() as session:
        assert session.get(PendingPurge, pid) is None


@pytest.mark.parametrize('count', [1, 13, 100])
def test_slide_counts_generate_in_bounded_batches(client, brief, count):
    project = client.post('/api/projects', json={**brief, 'slide_count': count}).json()
    assert client.post(f'/api/projects/{project["id"]}/generate').status_code == 202
    run = wait_run(client, project['id'], timeout=25)
    assert run['status'] == 'completed', run
    assert run['completed_slides'] == count
    saved = client.get(f'/api/projects/{project["id"]}').json()
    assert len(saved['presentation']['slides']) == count
    if count == 100:
        deck = saved['presentation']
        for slide in deck['slides']:
            slide['notes'] = 'Я' * 2000
            for el in slide['elements']:
                if el['kind'] == 'text' and el['role'] == 'body':
                    el['text'] = 'Я' * 600
        payload = {'revision': saved['revision'], 'presentation': deck}
        assert len(json.dumps(payload, ensure_ascii=False).encode()) > 1024 * 1024
        assert client.put(f'/api/projects/{project["id"]}/presentation', json=payload).status_code == 200


async def test_batch_resume_keeps_completed_slides_and_does_not_repeat(settings, brief):
    store = Store(settings.data_dir); store.migrate()
    brief = {**brief, 'slide_count': 13}
    class FailSecondBatch(MockProvider):
        async def outline(self, request, **kwargs):
            if kwargs.get('offset', 0) >= 6:
                raise RuntimeError('Intentional second-batch failure')
            return await super().outline(request, **kwargs)
    pipeline = Pipeline(store, settings); pipeline.registry.providers['mock'] = FailSecondBatch()
    with store.session.begin() as session:
        project = Project(brief=brief); session.add(project); session.flush(); pid = project.id
    run_id = pipeline.start(pid); await asyncio.gather(*pipeline.tasks.values())
    with store.session() as session:
        run = session.get(Run, run_id)
        assert run.status == 'failed' and len(run.artifacts['outline_partial']['slides']) == 6
        first = run.artifacts['outline_partial']['slides']
    offsets = []
    class Continue(MockProvider):
        async def outline(self, request, **kwargs):
            offsets.append(kwargs['offset'])
            assert kwargs['previous_titles']
            return await super().outline(request, **kwargs)
    pipeline.registry.providers['mock'] = Continue()
    pipeline.resume(run_id); await asyncio.gather(*pipeline.tasks.values())
    with store.session() as session:
        run = session.get(Run, run_id)
        assert run.status == 'completed' and offsets == [6, 12]
        assert run.artifacts['outline']['slides'][:6] == first
    store.engine.dispose()


def test_custom_design_and_image_prompts_persist_and_export(client, app, brief):
    custom = {**brief, 'slide_count': 2, 'style': 'custom', 'design_prompt': 'Warm ivory background, dark navy titles, rust accent, illustration on the right', 'include_images': True}
    project = client.post('/api/projects', json=custom).json(); pid = project['id']
    client.post(f'/api/projects/{pid}/generate')
    run = wait_run(client, pid)
    assert run['status'] == 'completed', run
    saved = client.get(f'/api/projects/{pid}').json()
    deck = saved['presentation']
    assert deck['theme']['name'] == 'custom' and deck['theme']['background'] == '#FFF9F0'
    assert all(slide['layout'] == 'custom' for slide in deck['slides'])
    images = [el for slide in deck['slides'] for el in slide['elements'] if el['kind'] == 'image']
    assert len(images) == 2 and all(el['asset_id'] is None and el['image_prompt'] for el in images)
    html = client.get(f'/api/projects/{pid}/export/html')
    assert html.status_code == 200 and 'image-placeholder' in html.text and '<img src=' not in html.text
    with app.state.store.session() as session:
        stored_run = session.get(Run, run['id'])
        assert set(stored_run.artifacts) == {'outline', 'design', 'compose', 'render'}
        assert stored_run.artifacts['design']['name'].startswith('MOCK')


def test_manual_prompt_is_validated_and_not_saved_until_user_save(client, generated):
    pid = generated['id']; before = generated['presentation']
    request = {'revision': generated['revision'], 'slide_title': 'Local AI', 'slide_text': 'Private local inference', 'instruction': 'Orange and navy palette'}
    response = client.post(f'/api/projects/{pid}/image-prompt', json=request)
    assert response.status_code == 200 and response.json()['mock'] and 'Orange' in response.json()['prompt']
    assert client.get(f'/api/projects/{pid}').json()['presentation'] == before
    assert client.post(f'/api/projects/{pid}/image-prompt', json={**request, 'revision': generated['revision'] - 1}).status_code == 409
    assert client.post(f'/api/projects/{pid}/image-prompt', json={**request, 'instruction': 'x' * 2001}).status_code == 422


async def test_lmstudio_design_uses_description_repairs_invalid_geometry(settings, monkeypatch):
    brief = Brief(name='Design', topic='Local AI', style='custom', slide_count=1, design_prompt='Indigo background and coral accent', include_images=True)
    outline = await MockProvider().outline(brief)
    plan = await MockProvider().design(brief, outline)
    answers = [plan.model_dump(mode='json'), plan.model_dump(mode='json')]
    answers[0]['content']['title']['x'] = 1279
    calls = []
    def handle(request):
        if request.url.path == '/api/v1/models':
            return httpx.Response(200, json={'models': [{'key': 'test', 'type': 'llm', 'loaded_instances': [{'id': 'user', 'config': {'context_length': 8192}}]}]})
        payload = json.loads(request.content); calls.append(payload)
        assert payload['response_format']['json_schema']['name'] == 'DesignPlan'
        assert brief.design_prompt in payload['messages'][1]['content']
        return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps(answers[len(calls) - 1])}}]})
    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, 'AsyncClient', lambda **kw: original(transport=httpx.MockTransport(handle), **kw))
    provider = LMStudioProvider(settings.model_copy(update={'lmstudio_model': 'test'}))
    assert await provider.design(brief, outline) == plan
    assert len(calls) == 2


def test_design_and_placeholder_schema_reject_invalid_data():
    with pytest.raises(ValidationError):
        Brief(name='Test', topic='Topic', style='custom')
    with pytest.raises(ValidationError):
        Element(kind='image', x=0, y=0, width=100, height=100)
    image = Element(kind='image', x=0, y=0, width=100, height=100, image_prompt='A calm landscape in warm tones')
    assert image.asset_id is None
    with pytest.raises(ValidationError):
        Element(kind='text', text='Text', x=0, y=0, width=100, height=100, image_prompt='hidden prompt')


def test_prompt_rechecks_revision_after_waiting_for_model(client, app, generated):
    from app.schemas import ImagePrompt
    class ChangedDuringInference(MockProvider):
        async def image_prompt(self, brief, request):
            with app.state.store.session.begin() as session:
                session.get(Project, generated['id']).revision += 1
            return ImagePrompt(prompt='A warm editorial illustration for the slide')
    app.state.pipeline.registry.providers['mock'] = ChangedDuringInference()
    response = client.post(f'/api/projects/{generated["id"]}/image-prompt', json={'revision': generated['revision'], 'slide_title': 'Local AI'})
    assert response.status_code == 409


def test_late_pdf_cannot_recreate_a_purged_project(client, app, generated, monkeypatch):
    import app.main as module
    pid = generated['id']; folder = app.state.store.project_dir(pid)
    def concurrent_export(*args):
        trashed = client.delete(f'/api/projects/{pid}?revision={generated["revision"]}').json()
        assert client.delete(f'/api/projects/{pid}/permanent?revision={trashed["revision"]}').status_code == 200
        return b'%PDF completed after project deletion'
    app.state.browser_available = True
    monkeypatch.setattr(module, 'export_pdf', concurrent_export)
    assert client.get(f'/api/projects/{pid}/export/pdf').status_code == 404
    assert not folder.exists()


async def test_colliding_llm_regions_reflow_without_replacing_style():
    brief = Brief(name='Design', topic='Topic', style='custom', design_prompt='A dark editorial composition', include_images=True)
    outline = await MockProvider().outline(brief)
    raw = (await MockProvider().design(brief, outline)).model_dump(mode='json')
    raw['cover']['title'].update(y=50, height=180)
    raw['cover']['body'].update(y=200, width=1100)
    raw['cover']['image'].update(x=750, y=180)
    plan = DesignPlan.model_validate(raw)
    assert plan.palette.model_dump() == raw['palette']
    assert plan.cover.decorations[0].model_dump() == raw['cover']['decorations'][0]
    assert plan.cover.title.font_size == raw['cover']['title']['font_size']
    assert plan.cover.body.y >= plan.cover.title.y + plan.cover.title.height
    assert plan.cover.body.x + plan.cover.body.width < plan.cover.image.x
    assert plan.cover.image.y >= plan.cover.title.y + plan.cover.title.height


def test_llm_corner_decorations_clip_without_relaxing_content_or_ir():
    from app.schemas import DesignBox, DesignShape, Element
    shape = DesignShape(x=-50, y=-50, width=300, height=300, radius=150, fill='#DDEEFF')
    assert (shape.x, shape.y, shape.width, shape.height) == (0, 0, 250, 250)
    bottom = DesignShape(x=1200, y=650, width=200, height=200, fill='#DDEEFF')
    assert (bottom.x, bottom.y, bottom.width, bottom.height) == (1200, 650, 80, 70)
    for model, extra in ((DesignBox, {}), (Element, {'id': str(uuid4()), 'kind': 'shape', 'fill': '#DDEEFF'})):
        with pytest.raises(ValueError): model(x=-50, y=0, width=300, height=300, **extra)
    for bad in ({'x': -2000}, {'x': -400}, {'width': float('inf')}, {'x': float('nan')}):
        with pytest.raises(ValueError): DesignShape(**{'x': 0, 'y': 0, 'width': 300, 'height': 300, 'fill': '#DDEEFF', **bad})


@pytest.mark.parametrize('images', [False, True])
def test_design_schema_requires_the_requested_image_slots(images):
    from app.providers.requests import design_schema
    schema = design_schema(Brief(name='Design', topic='Create slides', include_images=images))
    layout = schema['$defs']['DesignLayout']
    assert 'image' in layout['required']
    if images:
        assert layout['properties']['image'] == {'$ref': '#/$defs/DesignImageFrame'}
        assert schema['$defs']['DesignImageFrame']['properties']['width']['minimum'] == 150
        assert schema['$defs']['DesignImageFrame']['properties']['height']['minimum'] == 150
    else:
        assert layout['properties']['image'] == {'type': 'null'}


async def test_small_llm_frames_expand_and_reflow_inside_canvas():
    brief = Brief(name='Design', topic='Create teaching slides', include_images=True)
    outline = await MockProvider().outline(brief)
    raw = (await MockProvider().design(brief, outline)).model_dump(mode='json')
    raw['cover']['title'].update(x=1100, y=650, width=100, height=40)
    raw['cover']['body'].update(x=1100, y=650, width=100, height=60)
    raw['cover']['image'].update(x=1100, y=650, width=100, height=60)
    plan = DesignPlan.model_validate(raw)
    check_design(brief, plan)
    assert plan.cover.title.width >= 240 and plan.cover.title.height >= 80
    assert plan.cover.body.width >= 240 and plan.cover.body.height >= 180
    assert plan.cover.image.width >= 150 and plan.cover.image.height >= 150
    for box in (plan.cover.title, plan.cover.body, plan.cover.image):
        assert 0 <= box.x and 0 <= box.y and box.x + box.width <= 1280 and box.y + box.height <= 720
    assert plan.palette.model_dump() == raw['palette']


async def test_llm_background_does_not_hide_accent_shapes():
    from app.renderers.engine import browser_available, export_png
    from app.schemas import DesignShape
    from PIL import Image
    from io import BytesIO
    if not await asyncio.to_thread(browser_available):
        pytest.skip('Chromium is not installed')
    brief = Brief(name='Design', topic='Topic', style='custom', design_prompt='A warm editorial composition', include_images=True)
    outline = await MockProvider().outline(brief)
    plan = await MockProvider().design(brief, outline)
    plan.cover.decorations.append(DesignShape(x=0, y=0, width=1280, height=720, fill='#FFF9F0'))
    deck = compose(str(uuid4()), brief, outline, 'mock', '', plan)
    png = await asyncio.to_thread(export_png, deck, 0)
    assert Image.open(BytesIO(png)).convert('RGB').getpixel((80, 66)) == (181, 77, 48)
