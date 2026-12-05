import asyncio
from io import BytesIO
import json
from types import SimpleNamespace
from uuid import uuid4
import zipfile

from PIL import Image
from pypdf import PdfWriter
import pytest
from sqlalchemy import select

from app.db import PendingFilePurge, Project, ProjectFile, Run
from app.providers.text import MockProvider
from app.schemas import ReferenceSettings, StyleObservation
from app.style_profiles import apply_profile, derive_profile
from conftest import wait_run


def png(color='#CC8822'):
    stream = BytesIO(); Image.new('RGB', (480, 270), color).save(stream, 'PNG'); return stream.getvalue()


def upload(client, pid, revision, name='reference.png', data=None, role='reference'):
    return client.post(f'/api/projects/{pid}/files', params={'revision': revision, 'name': name, 'role': role}, content=data if data is not None else png(), headers={'Content-Type': 'application/octet-stream'})


def test_upload_cache_profile_generation_and_deleted_reference_survival(client, app, brief):
    pid = client.post('/api/projects', json={**brief, 'slide_count': 3}).json()['id']
    response = upload(client, pid, 1); assert response.status_code == 201, response.text
    row = response.json(); fid = row['id']
    assert row['previews'][0]['palette'] and row['text_characters'] == 0
    assert client.get(f'/api/projects/{pid}').json()['brief']['source_text'] == ''
    assert client.get(f'/api/projects/{pid}/files/{fid}/preview/1').headers['content-type'] == 'image/jpeg'
    assert client.get(f'/api/projects/{pid}/files/{fid}/download').content == png()
    assert upload(client, pid, 1).status_code == 409
    analysis = client.post(f'/api/projects/{pid}/files/{fid}/analyze', json={'revision': 2}).json()
    assert analysis['analysis']['provider'] == 'mock' and analysis['project_revision'] == 3
    cached = client.post(f'/api/projects/{pid}/files/{fid}/analyze', json={'revision': 3}).json()
    assert cached['cached'] and cached['project_revision'] == 3
    class Broken(MockProvider):
        async def analyze_reference(self, *args): raise ValueError('Vision failure')
    app.state.pipeline.registry.providers['mock'] = Broken()
    failed = client.post(f'/api/projects/{pid}/files/{fid}/analyze', json={'revision': 3, 'force': True})
    assert failed.status_code == 422
    assert client.get(f'/api/projects/{pid}/files/{fid}').json()['analysis'] == cached['analysis']
    app.state.pipeline.registry.providers['mock'] = MockProvider()
    profile = client.post(f'/api/projects/{pid}/style-profile/derive?revision=3').json()
    assert profile['evidence'][0]['reference_id'] == fid
    profile['palette']['accent'] = '#AB1234'
    saved = client.put(f'/api/projects/{pid}/style-profile', json={'revision': 3, 'profile': profile})
    assert saved.status_code == 200 and saved.json()['revision'] == 4
    assert client.delete(f'/api/projects/{pid}/files/{fid}?revision=4').status_code == 200
    assert client.get(f'/api/projects/{pid}/files/{fid}').status_code == 404
    client.post(f'/api/projects/{pid}/generate')
    run = wait_run(client, pid); assert run['status'] == 'completed', run
    deck = client.get(f'/api/projects/{pid}').json()['presentation']
    assert deck['theme']['accent'] == '#AB1234' and deck['generation']['style_profile_run_id'] == run['id']
    with app.state.store.session() as session:
        snapshot = session.get(Run, run['id']).artifacts['style_profile']
        assert snapshot['evidence'][0]['reference_id'] == fid
    assert (app.state.store.project_dir(pid) / 'style-profile.json').exists()
    current = client.get(f'/api/projects/{pid}').json()
    profile['palette']['accent'] = '#009988'
    current = client.put(f'/api/projects/{pid}/style-profile', json={'revision': current['revision'], 'profile': profile}).json()
    saved_style = client.post(f'/api/projects/{pid}/templates', json={'revision': current['revision'], 'name': 'Reference style', 'presentation': current['presentation'], 'content_slide_id': deck['slides'][1]['id']})
    assert saved_style.status_code == 201, saved_style.text
    manifest = client.get(f'/api/templates/{saved_style.json()["id"]}/manifest').json()
    assert manifest['style_profile']['palette']['accent'] == '#AB1234'  # The generation snapshot, not a later edit.
    second = client.post('/api/projects', json={**brief, 'slide_count': 3, 'style': 'template', 'template_id': saved_style.json()['id']}).json()
    client.post(f'/api/projects/{second["id"]}/generate')
    assert wait_run(client, second['id'])['status'] == 'completed'
    second = client.get(f'/api/projects/{second["id"]}').json()
    copied = client.post(f'/api/projects/{second["id"]}/templates', json={'revision': second['revision'], 'name': 'Copied reference style', 'presentation': second['presentation'], 'content_slide_id': second['presentation']['slides'][1]['id']})
    assert copied.status_code == 201
    assert client.get(f'/api/templates/{copied.json()["id"]}/manifest').json()['style_profile']['evidence'][0]['reference_id'] == fid


def test_source_extraction_requires_explicit_import_and_ownership(client, brief):
    pid = client.post('/api/projects', json=brief).json()['id']
    other = client.post('/api/projects', json=brief).json()['id']
    text = 'Слайд 1. Введение\nОбъяснение и пример.\n\nДомашнее задание: проверьте ответ.'
    row = upload(client, pid, 1, 'lecture.txt', text.encode('cp1251'), 'source').json()
    assert row['text_characters'] == len(text)
    assert client.get(f'/api/projects/{pid}').json()['brief']['source_text'] == ''
    assert client.post(f'/api/projects/{other}/files/{row["id"]}/import-source?revision=1').status_code == 404
    response = client.post(f'/api/projects/{pid}/files/{row["id"]}/import-source?revision=2')
    assert response.status_code == 200 and response.json()['brief']['source_text'] == text
    assert client.get(f'/api/projects/{other}/files/{row["id"]}/download').status_code == 404
    assert client.post(f'/api/projects/{pid}/files/{row["id"]}/analyze', json={'revision': 3}).status_code == 422


def test_pdf_preview_and_office_extraction_are_passive(client, brief):
    pid = client.post('/api/projects', json=brief).json()['id']
    writer = PdfWriter(); writer.add_blank_page(width=1280, height=720); writer.add_js('throw new Error("must not execute")')
    stream = BytesIO(); writer.write(stream)
    response = upload(client, pid, 1, 'sample.pdf', stream.getvalue()); assert response.status_code == 201, response.text
    pdf = response.json()
    assert pdf['pages'] == 1 and len(pdf['previews']) == 1 and pdf['warnings']
    for extension, path, body in [('docx', 'word/document.xml', '<w:document xmlns:w="urn:test"><w:p><w:r><w:t>Office source</w:t></w:r></w:p></w:document>'),
                                  ('pptx', 'ppt/slides/slide1.xml', '<p:sld xmlns:p="urn:test" xmlns:a="urn:a"><a:t>Presentation source</a:t></p:sld>')]:
        stream = BytesIO()
        with zipfile.ZipFile(stream, 'w') as archive:
            archive.writestr('[Content_Types].xml', '<Types/>'); archive.writestr(path, body)
        revision = client.get(f'/api/projects/{pid}').json()['revision']
        response = upload(client, pid, revision, 'sample.' + extension, stream.getvalue(), 'source')
        assert response.status_code == 201, response.text
        assert response.json()['text_characters'] > 0


@pytest.mark.parametrize('name,data,role', [('fake.png', b'<svg><script>alert(1)</script></svg>', 'reference'), ('code.html', b'<script/>', 'reference'),
    ('bad.docx', b'not zip', 'source'), ('binary.txt', b'\x00\x01', 'source')])
def test_bad_files_are_rejected_without_project_mutation(client, brief, name, data, role):
    pid = client.post('/api/projects', json=brief).json()['id']
    response = upload(client, pid, 1, name, data, role)
    assert response.status_code == 422, response.text
    assert client.get(f'/api/projects/{pid}').json()['revision'] == 1
    assert client.get(f'/api/projects/{pid}/files').json() == []


@pytest.mark.parametrize('bad_name,body', [('../escape', '<doc/>'), ('word/document.xml', '<!DOCTYPE x [<!ENTITY x SYSTEM "file:///etc/passwd">]><doc>&x;</doc>')])
def test_office_paths_and_entities_rejected(client, brief, bad_name, body):
    pid = client.post('/api/projects', json=brief).json()['id']; stream = BytesIO()
    with zipfile.ZipFile(stream, 'w') as archive:
        archive.writestr('[Content_Types].xml', '<Types/>'); archive.writestr(bad_name, body)
    assert upload(client, pid, 1, 'unsafe.docx', stream.getvalue(), 'source').status_code == 422


def test_permanent_project_delete_cleans_document_rows(client, app, brief):
    pid = client.post('/api/projects', json=brief).json()['id']
    row = upload(client, pid, 1).json()
    project = client.delete(f'/api/projects/{pid}?revision=2').json()
    assert client.delete(f'/api/projects/{pid}/permanent?revision={project["revision"]}').status_code == 200
    with app.state.store.session() as session: assert session.get(ProjectFile, row['id']) is None


async def test_priority_masks_negative_and_scoped_style(generated):
    from app.schemas import Presentation
    observation = await MockProvider().analyze_reference(b'', 'image/jpeg')
    pid = generated['id']
    def row(priority, color, **options):
        analysis = observation.model_dump(mode='json'); analysis['palette']['accent'] = color
        return SimpleNamespace(id=str(uuid4()), project_id=pid, name='Reference', role='reference', sha256='a' * 64,
            settings=ReferenceSettings(priority=priority, **options).model_dump(mode='json'),
            analysis={'provider': 'mock', 'model': '', 'page': 1, 'observation': analysis})
    refs = [row(20, '#112233'), row(80, '#AA3322'), row(100, '#00FF00', kind='negative'), row(90, '#445566', scope='slides', slides=[2])]
    profile = derive_profile(refs)
    assert profile.palette.accent == '#AA3322' and any(item.evidence.settings.kind == 'negative' for item in profile.overrides)
    initial = Presentation.model_validate(generated['presentation'])
    surfaces = {e.id for e in initial.slides[1].elements if e.kind == 'shape' and e.fill == initial.theme.surface}
    deck = apply_profile(initial, profile)
    assert deck.slides[1].elements[0].color in ('#445566', profile.palette.foreground)
    assert deck.theme.accent == '#AA3322'
    assert deck.slides[0].background == profile.palette.background
    assert all(e.fill == observation.palette.surface for e in deck.slides[1].elements if e.id in surfaces)


def test_template_manifest_has_tokens_and_constraints(client):
    tid = client.get('/api/templates').json()[0]['id']
    manifest = client.get(f'/api/templates/{tid}/manifest').json()
    assert manifest['manifest_version'] == '2.0' and manifest['layouts'][:3] == ['cover', 'content', 'closing']
    assert len(manifest['layouts']) == 8 and manifest['tokens']['colors']['background'] and manifest['constraints']['max_elements'] == 30


def test_missing_document_mirror_recovers_from_sqlite(client, app, brief):
    pid = client.post('/api/projects', json=brief).json()['id']; row = upload(client, pid, 1).json()
    path = app.state.store.project_dir(pid) / 'files' / row['id'] / 'original.bin'
    path.unlink()
    assert client.get(f'/api/projects/{pid}/files/{row["id"]}/download').content == png()
    app.state.store.recover()
    assert path.read_bytes() == png()


def test_extracted_text_and_request_limits_do_not_truncate(client, brief):
    pid = client.post('/api/projects', json=brief).json()['id']
    assert upload(client, pid, 1, 'long.txt', b'x' * 200001, 'source').status_code == 422
    assert upload(client, pid, 1, 'huge.pdf', b'x' * (10 * 1024 * 1024 + 1)).status_code == 413
    assert client.get(f'/api/projects/{pid}').json()['revision'] == 1


def test_revision_is_rechecked_after_vision_inference(client, app, brief):
    from concurrent.futures import ThreadPoolExecutor
    import threading
    started = threading.Event()
    class Delayed(MockProvider):
        async def analyze_reference(self, *args):
            started.set(); await asyncio.sleep(.4); return await super().analyze_reference(*args)
    app.state.pipeline.registry.providers['mock'] = Delayed()
    pid = client.post('/api/projects', json=brief).json()['id']; row = upload(client, pid, 1).json(); fid = row['id']
    with ThreadPoolExecutor() as pool:
        future = pool.submit(client.post, f'/api/projects/{pid}/files/{fid}/analyze', json={'revision': 2})
        assert started.wait(5)
        updated = client.put(f'/api/projects/{pid}/files/{fid}', json={'revision': 2, 'settings': {**row['settings'], 'comment': 'Changed while inference was pending'}})
        assert updated.status_code == 200
        assert future.result().status_code == 409
    assert client.get(f'/api/projects/{pid}/files/{fid}').json()['analysis'] is None


async def test_vision_wire_format_and_repair_do_not_repeat_image(settings):
    import httpx
    from app.providers.lmstudio import LMStudioProvider
    good = (await MockProvider().analyze_reference(b'', 'image/png')).model_dump(mode='json'); calls = []
    def handle(request):
        if request.url.path == '/api/v1/models':
            return httpx.Response(200, json={'models': [{'key': 'test', 'type': 'llm', 'capabilities': {'vision': True},
                'loaded_instances': [{'id': 'user-owned', 'config': {'context_length': 8192}}]}]})
        payload = json.loads(request.content); calls.append(payload)
        answer = json.loads(json.dumps(good))
        if len(calls) == 1: answer['palette']['background'] = 'blue'
        return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps(answer)}, 'finish_reason': 'stop'}]})
    provider = LMStudioProvider(settings.model_copy(update={'lmstudio_model': 'test'}))
    provider.client = lambda **kwargs: httpx.AsyncClient(base_url='http://localhost:1234', transport=httpx.MockTransport(handle))
    result = await provider.analyze_reference(png(), 'image/png')
    assert result.palette.background == good['palette']['background'] and len(calls) == 2
    assert 'image_url' in json.dumps(calls[0]['messages'])
    assert 'image_url' not in json.dumps(calls[1]['messages'])
    assert provider._owned_instances == set()


async def test_scoped_guidance_respects_masks_and_selected_element(generated):
    from app.schemas import Presentation
    from app.style_profiles import guidance
    obs = (await MockProvider().analyze_reference(b'', 'image/jpeg')).model_dump(mode='json')
    deck = Presentation.model_validate(generated['presentation'])
    title = next(e for e in deck.slides[1].elements if e.role == 'title')
    def reference(options, observation):
        return SimpleNamespace(id=str(uuid4()), project_id=generated['id'], name='Style only', role='reference', sha256='b' * 64,
            settings=ReferenceSettings(**options).model_dump(mode='json'), analysis={'provider': 'mock', 'model': '', 'page': 1, 'observation': observation})
    specific = json.loads(json.dumps(obs)); specific['palette']['foreground'] = '#AA6622'
    profile = derive_profile([reference({}, obs), reference({'scope': 'element', 'element_id': title.id, 'element_slide': 2, 'use_imagery': False}, specific)])
    assert not guidance(profile, 0, 1)['scoped']
    assert guidance(profile, 1, 1)['scoped'][0]['image_style'] == ''
    deck = apply_profile(deck, profile)
    assert next(e for e in deck.slides[1].elements if e.id == title.id).color == '#AA6622'
    assert next(e for e in deck.slides[0].elements if e.role == 'title').color == obs['palette']['foreground']


def test_upload_changes_rejected_during_active_run(client, app, brief):
    class Slow(MockProvider):
        async def outline(self, *args, **kwargs): await asyncio.sleep(10)
    pid = client.post('/api/projects', json=brief).json()['id']; row = upload(client, pid, 1).json()
    app.state.pipeline.registry.providers['mock'] = Slow()
    run = client.post(f'/api/projects/{pid}/generate').json()
    assert upload(client, pid, 2).status_code == 409
    assert client.delete(f'/api/projects/{pid}/files/{row["id"]}?revision=2').status_code == 409
    assert client.post(f'/api/projects/{pid}/files/{row["id"]}/analyze', json={'revision': 2}).status_code == 409
    assert client.post(f'/api/runs/{run["id"]}/cancel').status_code == 200


async def test_mock_style_remains_identified_when_content_provider_changes(generated):
    from app.schemas import Presentation
    from app.renderers.engine import render_html
    observation = (await MockProvider().analyze_reference(b'', 'image/jpeg')).model_dump(mode='json')
    row = SimpleNamespace(id=str(uuid4()), project_id=generated['id'], name='Demo reference', role='reference', sha256='c' * 64,
        settings=ReferenceSettings().model_dump(mode='json'), analysis={'provider': 'mock', 'model': '', 'page': 1, 'observation': observation})
    deck = Presentation.model_validate(generated['presentation']); deck.generation['provider'] = 'lmstudio'
    deck = apply_profile(deck, derive_profile([row]))
    assert deck.generation['style_profile_mock'] == 'true'
    assert all(any(e.ai and e.ai.provider == 'mock' for e in s.elements) for s in deck.slides)
    assert 'MOCK' in render_html(deck)
