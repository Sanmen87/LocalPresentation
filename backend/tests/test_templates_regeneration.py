import asyncio
import json
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.db import DesignTemplate, FontAsset, Project, Store
from app.fonts import FontStore
from app.main import create_app
from app.providers.lmstudio import LMStudioProvider
from app.providers.text import MockProvider
from app.regeneration import cancellable, proposal
from app.schemas import AITrace, ElementPatch, Slide, SlideRewrite
from app.templates import TemplateStore
from conftest import wait_run
from test_images import upload
from test_trash_fonts import upload_font


def save_style(client, project, deck=None):
    deck = deck or project['presentation']
    return client.post(f'/api/projects/{project["id"]}/templates', json={
        'revision': project['revision'], 'presentation': deck, 'name': 'My saved style',
        'description': 'Warm editorial palette', 'content_slide_id': deck['slides'][1]['id']})


def scope_request(project, element=False):
    slide = project['presentation']['slides'][0]
    return {'revision': project['revision'], 'presentation': project['presentation'], 'slide_id': slide['id'],
            'element_id': next(el['id'] for el in slide['elements'] if el['kind'] == 'text' and el['role'] == 'title') if element else None,
            'instruction': 'Make the message shorter and more concrete'}


def test_template_copies_fonts_strips_content_and_outlives_source(client, app, generated, brief, settings):
    source = generated; pid = source['id']; font = upload_font(client, source).json(); image = upload(client, source)
    deck = json.loads(json.dumps(source['presentation']))
    deck['theme']['font_asset_id'] = font['id']
    deck['slides'][0]['elements'].append({'id': str(uuid4()), 'kind': 'image', 'x': 800, 'y': 320, 'width': 300, 'height': 220,
                                         'asset_id': image['id'], 'image_prompt': 'SECRET photo scene', 'alt': 'SECRET photograph'})
    title = next(el for el in deck['slides'][0]['elements'] if el['role'] == 'title')
    title['text'] = 'SECRET project content'
    response = save_style(client, source, deck)
    assert response.status_code == 201, response.text
    style = response.json(); tid = style['id']
    assert style['font_count'] == 1 and not style['supports_images']
    with app.state.store.session() as session:
        row = session.get(DesignTemplate, tid)
        raw = json.dumps(row.spec)
        assert 'SECRET' not in raw and image['id'] not in raw
        assert all('project_id' not in metadata for metadata in row.fonts.values())
    trashed = client.delete(f'/api/projects/{pid}?revision={source["revision"]}').json()
    assert client.delete(f'/api/projects/{pid}/permanent?revision={trashed["revision"]}').status_code == 200
    assert not app.state.store.project_dir(pid).exists()
    response = client.post('/api/projects', json={**brief, 'style': 'template', 'template_id': tid})
    assert response.status_code == 201, response.text
    project = response.json(); new_id = project['id']
    assert project['template_name'] == style['name']
    client.post(f'/api/projects/{new_id}/generate')
    assert wait_run(client, new_id)['status'] == 'completed'
    saved = client.get(f'/api/projects/{new_id}').json()
    copied = saved['presentation']['theme']['font_asset_id']
    assert copied != font['id']
    assert client.get(f'/api/projects/{new_id}/assets/fonts/{copied}').status_code == 200
    assert 'data:font/woff2' in client.get(f'/api/projects/{new_id}/export/html').text
    assert client.delete(f'/api/templates/{tid}?revision=99').status_code == 409
    assert client.delete(f'/api/templates/{tid}?revision=1').status_code == 200
    assert not TemplateStore(app.state.store).folder(tid).exists()
    assert all(row['id'] != tid for row in client.get('/api/templates').json())
    assert client.post('/api/projects', json={**brief, 'style': 'template', 'template_id': tid}).status_code == 404
    # Existing project owns an immutable snapshot, including independent font bytes.
    client.post(f'/api/projects/{new_id}/generate')
    assert wait_run(client, new_id)['status'] == 'completed'
    after = client.get(f'/api/projects/{new_id}').json()
    assert after['presentation'] == saved['presentation']
    with TestClient(create_app(settings)) as restarted:
        assert restarted.get(f'/api/projects/{new_id}/assets/fonts/{copied}').status_code == 200
        update = {**after['brief'], 'audience': 'Another audience', 'revision': after['revision']}
        assert restarted.put(f'/api/projects/{new_id}/brief', json=update).status_code == 200


def test_template_validation_and_owner_checks(client, generated, brief):
    project = generated
    assert save_style(client, {**project, 'revision': project['revision'] - 1}).status_code == 409
    deck = json.loads(json.dumps(project['presentation']))
    deck['project_id'] = str(uuid4())
    assert save_style(client, project, deck).status_code == 422
    deck = json.loads(json.dumps(project['presentation']))
    for slide in deck['slides']:
        slide['elements'] = [el for el in slide['elements'] if el['role'] != 'body']
    assert save_style(client, project, deck).status_code == 422
    style = save_style(client, project).json()
    assert client.post('/api/projects', json={**brief, 'style': 'template', 'template_id': style['id'], 'include_images': True}).status_code == 422


@pytest.mark.parametrize('element', [False, True])
def test_scoped_proposals_do_not_autosave_and_preserve_unselected_content(client, generated, element):
    request = scope_request(generated, element)
    response = client.post(f'/api/projects/{generated["id"]}/regenerate', json=request)
    assert response.status_code == 200, response.text
    candidate = response.json()['slide']; original = generated['presentation']['slides'][0]
    assert response.json()['mock'] and candidate['id'] == original['id']
    assert client.get(f'/api/projects/{generated["id"]}').json()['presentation'] == generated['presentation']
    if element:
        assert all(el == original['elements'][i] for i, el in enumerate(candidate['elements']) if el['id'] != request['element_id'])
        changed = next(el for el in candidate['elements'] if el['id'] == request['element_id'])
        assert changed['ai']['provider'] == 'mock' and changed['ai']['instruction'] == request['instruction']
    else:
        assert candidate['ai']['provider'] == 'mock'
    deck = json.loads(json.dumps(generated['presentation'])); deck['slides'][0] = candidate
    saved = client.put(f'/api/projects/{generated["id"]}/presentation', json={'revision': generated['revision'], 'presentation': deck})
    assert saved.status_code == 200
    assert saved.json()['presentation']['slides'][1:] == generated['presentation']['slides'][1:]
    assert 'class="mock-tag"' in client.get(f'/api/projects/{generated["id"]}/export/html').text


def test_block_image_preserves_owned_raster_and_updates_prompt(client, generated):
    from app.schemas import Element
    asset = upload(client, generated)
    request = scope_request(generated)
    image = Element(kind='image', x=800, y=300, width=300, height=200, asset_id=asset['id'], image_prompt='Old image prompt')
    request['presentation']['slides'][0]['elements'].append(image.model_dump(mode='json'))
    request['element_id'] = str(image.id)
    response = client.post(f'/api/projects/{generated["id"]}/regenerate', json=request)
    assert response.status_code == 200, response.text
    changed = next(el for el in response.json()['slide']['elements'] if el['id'] == str(image.id))
    assert changed['asset_id'] == asset['id'] and changed['image_prompt'] != image.image_prompt


def test_scoped_revision_rechecked_after_inference(client, app, generated):
    class Changed(MockProvider):
        async def regenerate(self, payload, instruction, schema, validate):
            result = await super().regenerate(payload, instruction, schema, validate)
            with app.state.store.session.begin() as session: session.get(Project, generated['id']).revision += 1
            return result
    app.state.pipeline.registry.providers['mock'] = Changed()
    response = client.post(f'/api/projects/{generated["id"]}/regenerate', json=scope_request(generated, True))
    assert response.status_code == 409


def test_scope_and_asset_injection_rejected(client, generated):
    request = scope_request(generated, True)
    request['element_id'] = str(uuid4())
    assert client.post(f'/api/projects/{generated["id"]}/regenerate', json=request).status_code == 422
    with pytest.raises(ValidationError): ElementPatch.model_validate({'asset_id': str(uuid4())})
    with pytest.raises(ValidationError): ElementPatch.model_validate({'text': 'Valid', 'kind': 'html'})
    slide = Slide.model_validate(generated['presentation']['slides'][0])
    with pytest.raises(ValueError): proposal(slide, SlideRewrite(remove_indices=[-1]))
    with pytest.raises(ValidationError): proposal(slide, ElementPatch(x=1279), slide.elements[0].id)


async def test_disconnect_cancels_provider_and_releases_resources():
    from app.resources import ResourceManager
    resources = ResourceManager(); started = asyncio.Event(); released = asyncio.Event()
    class Provider(MockProvider):
        async def release(self): released.set()
    class Request:
        async def is_disconnected(self): return started.is_set()
    async def work():
        async with resources.lease(Provider()):
            started.set(); await asyncio.sleep(10)
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as error: await cancellable(Request(), work())
    assert error.value.status_code == 499 and released.is_set() and resources.active_provider is None


async def test_real_provider_repairs_out_of_bounds_block_patch(settings, generated, monkeypatch):
    source = Slide.model_validate(generated['presentation']['slides'][0]); target = next(el for el in source.elements if el.kind == 'text' and el.role == 'title')
    calls = []
    def handle(request):
        if request.url.path == '/api/v1/models':
            return httpx.Response(200, json={'models': [{'key': 'test', 'type': 'llm', 'loaded_instances': [{'id': 'user', 'config': {'context_length': 8192}}]}]})
        calls.append(json.loads(request.content))
        raw = {'x': 1279} if len(calls) == 1 else {'text': 'A repaired heading'}
        return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps(raw)}}]})
    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, 'AsyncClient', lambda **kw: original(transport=httpx.MockTransport(handle), **kw))
    provider = LMStudioProvider(settings.model_copy(update={'lmstudio_model': 'test'}))
    patch = await provider.regenerate({'selected': {'text': target.text}}, 'Rewrite title', ElementPatch, lambda result: proposal(source, result, target.id))
    assert patch.text == 'A repaired heading' and len(calls) == 2
