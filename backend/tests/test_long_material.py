import json

import httpx
import pytest
from pydantic import ValidationError

from app.core import Settings
from app.db import Run
from app.materials import SourceMaterial, input_tokens
from app.providers.requests import design_messages, image_messages, outline_messages
from app.providers.text import MockProvider, ProviderRegistry
from app.schemas import Brief, ImagePromptRequest
from conftest import wait_run


def lecture(slides=24, repetitions=12):
    return '\n\n'.join(f'Слайд {i}. Раздел {i}\n' + f'Оригинальное объяснение и пример номер {i}. ' * repetitions + f'\nКОНЕЦ-РАЗДЕЛА-{i}' for i in range(1, slides + 1)) + '\n\nДомашнее задание: ПОСЛЕДНИЙ-МАРКЕР'


def test_long_brief_roundtrip_and_light_list(client, brief):
    source = lecture(); long_topic = 'Подробная идея. ' * 500
    response = client.post('/api/projects', json={**brief, 'topic': long_topic, 'source_text': source, 'context_tokens': 81920})
    assert response.status_code == 201, response.text
    project = response.json(); pid = project['id']
    assert project['brief']['source_text'] == source and project['brief']['topic'] == long_topic.strip()
    assert project['brief']['context_tokens'] == 81920
    row = client.get('/api/projects').json()[0]
    assert row['brief']['source_text'] == '' and row['source_characters'] == len(source)
    assert len(row['brief']['topic']) == 600
    assert client.get(f'/api/projects/{pid}').json()['brief']['source_text'] == source
    assert client.post('/api/projects', json={**brief, 'source_text': 'x' * 200001}).status_code == 422


def test_plain_source_partition_and_whole_context_are_lossless():
    source = '\n\n'.join(f'Paragraph {i}: ' + 'Объяснение и пример. ' * 30 for i in range(30))
    brief = Brief(name='Lecture', topic='Create slides from the lecture', source_text=source, slide_count=10)
    material = SourceMaterial(brief)
    assert ''.join(material.text[material.boundaries[i]:material.boundaries[i + 1]] for i in range(10)) == source
    small = json.loads(outline_messages(brief.model_copy(update={'slide_count': 1}), 0, 10, context_length=8192)[1]['content'])
    assert small['source_mode'] == 'parts' and small['source_excerpt'] != source
    large = json.loads(outline_messages(brief.model_copy(update={'slide_count': 1}), 0, 10, context_length=81920)[1]['content'])
    assert large['source_mode'] == 'whole' and large['source_excerpt'] == source


def test_repair_keeps_entire_source_without_overrunning_context():
    from app.providers.requests import repair_messages
    original = [{'role': 'user', 'content': 'Сохранить лекцию. ' * 300}]
    repaired = repair_messages(original, 'malformed output ' * 4000, ValueError('invalid JSON'), 8192, 4096)
    assert repaired[0] == original[0]
    assert input_tokens(repaired) + 4096 <= 8192
    with pytest.raises(ValueError, match='cannot fit'):
        repair_messages([{'role': 'user', 'content': 'x' * 24000}], '{}', ValueError('invalid'), 8192, 4096)


def test_whole_lecture_is_a_stable_prompt_prefix_when_counts_differ():
    brief = Brief(name='Lecture', topic='Create teaching slides', source_text=lecture(), slide_count=26)
    first = outline_messages(brief.model_copy(update={'slide_count': 3}), 0, 26, context_length=81920)
    next_batch = outline_messages(brief.model_copy(update={'slide_count': 3}), 3, 26, ['First slide'], context_length=81920)
    first_data, next_data = [json.loads(item[1]['content']) for item in (first, next_batch)]
    assert first_data['source_mode'] == next_data['source_mode'] == 'whole'
    assert first_data['source_excerpt'] == next_data['source_excerpt'] == brief.source_text
    prefix = '{"source_excerpt": ' + json.dumps(brief.source_text, ensure_ascii=False)
    assert first[1]['content'].startswith(prefix) and next_batch[1]['content'].startswith(prefix)
    slices = [json.loads(outline_messages(brief.model_copy(update={'slide_count': 1}), offset, 26, context_length=81920)[1]['content']) for offset in range(26)]
    assert ''.join(item['source_focus_excerpt'] for item in slices) == brief.source_text
    assert slices[4]['source_focus_excerpt'] != slices[0]['source_focus_excerpt']


def test_timeout_reduces_batch_without_repeating_completed_slides(client, app, brief):
    calls = []
    class SlowBatch(MockProvider):
        async def outline(self, request, **kwargs):
            offset = kwargs.get('offset', 0)
            calls.append((offset, request.slide_count))
            if offset > 0 and request.slide_count > 1: raise TimeoutError()
            return await super().outline(request, **kwargs)
    app.state.pipeline.registry.providers['mock'] = SlowBatch()
    source = lecture(8)
    pid = client.post('/api/projects', json={**brief, 'source_text': source, 'slide_count': 8, 'include_images': True}).json()['id']
    client.post(f'/api/projects/{pid}/generate')
    run = wait_run(client, pid); assert run['status'] == 'completed', run
    assert calls[:3] == [(0, 3), (3, 3), (3, 1)]
    assert calls[3:] == [(i, 1) for i in range(4, 8)]
    with app.state.store.session() as session:
        artifacts = session.get(Run, run['id']).artifacts
        assert artifacts['outline_batch_limit'] == 1
        ranges = artifacts['source_material']['batches']
        assert ranges[-1]['mode'] in ('semantic_plan', 'semantic_summary')


def test_single_slide_timeout_is_explicit_and_resume_reuses_checkpoint(client, app, brief):
    calls = []
    class TimeoutProvider(MockProvider):
        async def outline(self, request, **kwargs):
            offset = kwargs.get('offset', 0); calls.append((offset, request.slide_count))
            if offset > 0: raise TimeoutError()
            return await super().outline(request, **kwargs)
    app.state.pipeline.registry.providers['mock'] = TimeoutProvider()
    pid = client.post('/api/projects', json={**brief, 'source_text': lecture(8), 'slide_count': 8, 'include_images': True}).json()['id']
    client.post(f'/api/projects/{pid}/generate')
    run = wait_run(client, pid); assert run['status'] == 'failed'
    assert calls == [(0, 3), (3, 3), (3, 1)]
    assert 'слайда 4' in run['error'] and 'Сохранено слайдов: 3 из 8' in run['error']
    class Recorder(MockProvider):
        async def outline(self, request, **kwargs):
            calls.append((kwargs.get('offset', 0), request.slide_count))
            return await super().outline(request, **kwargs)
    app.state.pipeline.registry.providers['mock'] = Recorder()
    # A legacy run may contain only the old generic TimeoutError string.
    with app.state.store.session.begin() as session:
        saved = session.get(Run, run['id']); saved.error = 'TimeoutError'
        saved.artifacts = {key:value for key,value in saved.artifacts.items() if key != 'outline_batch_limit'}
    client.post(f'/api/runs/{run["id"]}/resume')
    resumed = wait_run(client, pid); assert resumed['status'] == 'completed', resumed
    assert calls[3] == (3, 1) and sum(offset == 0 for offset, _ in calls) == 1


def test_entire_lecture_reaches_batches_and_titles_are_preserved(client, app, brief):
    sent = []; analyzed = []
    class Recorder(MockProvider):
        async def planning(self, task, messages, schema, validate, **kwargs):
            if task == 'analysis': analyzed.extend(json.loads(messages[-1]['content'])['source'])
            return await super().planning(task, messages, schema, validate, **kwargs)
        async def planned_outline(self, request, messages):
            assert input_tokens(messages) + 4096 <= 8192
            sent.append(json.loads(messages[1]['content']))
            return await super().planned_outline(request, messages)
    app.state.pipeline.registry.providers['mock'] = Recorder()
    source = lecture(); response = client.post('/api/projects', json={**brief, 'source_text': source, 'slide_count': 24})
    pid = response.json()['id']; client.post(f'/api/projects/{pid}/generate')
    run = wait_run(client, pid, timeout=30); assert run['status'] == 'completed', run
    assert ''.join(item['text'] for item in analyzed) == source
    assert all(item['source_mode'] in ('semantic_plan', 'semantic_summary') for item in sent)
    assert all('source_excerpt' not in item and 'source_text' not in item for item in sent)
    saved = client.get(f'/api/projects/{pid}').json()
    assert [slide['title'] for slide in saved['presentation']['slides']] == [f'Раздел {i}' for i in range(1, 25)]
    assert saved['brief']['source_text'] == source
    with app.state.store.session() as session:
        artifacts = session.get(Run, run['id']).artifacts
        assert artifacts['source_material']['characters'] == len(source)
        assert len(artifacts['source_material']['batches']) == len(sent)
        assert artifacts['plan']['coverage']['linked_chunks'] == artifacts['plan']['coverage']['total_chunks']


def test_lecture_resume_does_not_repeat_completed_source(client, app, brief):
    class StopAfterFirst(MockProvider):
        async def outline(self, request, **kwargs):
            if kwargs.get('offset', 0) > 0: raise RuntimeError('Intentional source interruption')
            return await super().outline(request, **kwargs)
    app.state.pipeline.registry.providers['mock'] = StopAfterFirst()
    pid = client.post('/api/projects', json={**brief, 'source_text': lecture(), 'slide_count': 24}).json()['id']
    client.post(f'/api/projects/{pid}/generate'); failed = wait_run(client, pid)
    assert failed['status'] == 'failed' and failed['completed_slides'] > 0
    offsets = []
    class Continue(MockProvider):
        async def outline(self, request, **kwargs):
            offsets.append(kwargs['offset']); return await super().outline(request, **kwargs)
    app.state.pipeline.registry.providers['mock'] = Continue()
    assert client.post(f'/api/runs/{failed["id"]}/resume').status_code == 202
    assert wait_run(client, pid, timeout=30)['status'] == 'completed'
    assert offsets[0] == failed['completed_slides'] and 0 not in offsets


async def test_selected_80k_is_used_for_native_model_load(settings, monkeypatch):
    brief = Brief(name='Large lecture', topic='Compose a presentation', source_text=lecture(), slide_count=1, context_tokens=81920)
    answer = await MockProvider().outline(brief)
    calls = []; loaded = False
    def handle(request):
        nonlocal loaded
        calls.append(request.url.path)
        if request.url.path == '/api/v1/models':
            return httpx.Response(200, json={'models': [{'key': 'test', 'type': 'llm', 'max_context_length': 262144, 'loaded_instances': [{'id': 'owned', 'config': {'context_length': 81920}}] if loaded else []}]})
        data = json.loads(request.content)
        if request.url.path.endswith('/load'):
            assert data['context_length'] == 81920; loaded = True
            return httpx.Response(200, json={'instance_id': 'owned', 'load_config': {'context_length': 81920}})
        if request.url.path.endswith('/unload'):
            loaded = False; return httpx.Response(200, json={})
        assert request.url.path == '/v1/chat/completions'
        assert json.loads(data['messages'][1]['content'])['source_excerpt'] == brief.source_text
        assert data['max_tokens'] == 4096
        return httpx.Response(200, json={'choices': [{'message': {'content': answer.model_dump_json()}}]})
    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, 'AsyncClient', lambda **kw: original(transport=httpx.MockTransport(handle), **kw))
    registry = ProviderRegistry(settings.model_copy(update={'lmstudio_model': 'test'}))
    provider = registry.get('lmstudio', 81920)
    assert registry.get('lmstudio').settings.lmstudio_context_length == 8192
    assert await provider.outline(brief) == answer
    await provider.release(); assert provider.unload_verified


@pytest.mark.parametrize('maximum,instances,error', [
    (32768, [], 'maximum'),
    (262144, [{'id': 'user', 'config': {'context_length': 8192}}], 'smaller context'),
])
async def test_80k_rejects_unsupported_or_user_owned_small_window(settings, monkeypatch, maximum, instances, error):
    calls = []
    def handle(request):
        calls.append(request.url.path)
        return httpx.Response(200, json={'models': [{'key': 'test', 'type': 'llm', 'max_context_length': maximum, 'loaded_instances': instances}]})
    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, 'AsyncClient', lambda **kw: original(transport=httpx.MockTransport(handle), **kw))
    provider = ProviderRegistry(settings.model_copy(update={'lmstudio_model': 'test'})).get('lmstudio', 81920)
    with pytest.raises(ValueError, match=error): await provider.outline(Brief(name='Test', topic='Topic'))
    await provider.release(); assert calls == ['/api/v1/models']


async def test_other_provider_tasks_do_not_repeat_full_source(brief):
    request = Brief.model_validate({**brief, 'source_text': lecture()})
    outline = await MockProvider().outline(request)
    design = design_messages(request, outline)
    image = image_messages(request, ImagePromptRequest(revision=1, slide_title='Title'))
    assert all('source_text' not in json.loads(messages[1]['content'])['brief'] for messages in (design, image))
    assert all('ПОСЛЕДНИЙ-МАРКЕР' not in messages[1]['content'] for messages in (design, image))


def test_context_bounds_accept_80k_and_model_max():
    assert Settings(lmstudio_context_length=81920).lmstudio_context_length == 81920
    assert Settings(lmstudio_context_length=262144).lmstudio_context_length == 262144
    with pytest.raises(ValidationError): Settings(lmstudio_context_length=262145)
