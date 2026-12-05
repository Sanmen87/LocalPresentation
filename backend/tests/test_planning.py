import json

import pytest
from pydantic import ValidationError

from app.db import Run
from app.materials import input_tokens
from app.planning import Planner, SemanticMap, allocate_events, count_bounds, planned_outline_messages, planning_repair, prompt, source_chunks, validate_map
from app.providers.text import MockProvider
from app.schemas import Brief
from conftest import wait_run


def test_source_ids_are_stable_lossless_and_independent_of_slide_count(brief):
    text = '\n\n'.join(f'Абзац {i}. ' + 'Содержание с примером. ' * 60 for i in range(20)) + '\nДомашнее задание: END'
    a = Brief.model_validate({**brief, 'source_text': text, 'slide_count': 4})
    b = a.model_copy(update={'slide_count': 26})
    chunks = source_chunks(a)
    assert chunks == source_chunks(b)
    assert ''.join(c['text'] for c in chunks) == text
    assert all(text[c['start']:c['end']] == c['text'] for c in chunks)


def test_map_rejects_unknown_missing_and_conflicting_references():
    data = {'events': [{'title': 'Topic', 'summary': 'Summary', 'kind': 'example', 'importance': 'high', 'source_ids': ['p0001'], 'must_keep': []}], 'omitted': []}
    with pytest.raises(ValueError): validate_map(SemanticMap.model_validate(data), ['p0001', 'p0002'])
    with pytest.raises(ValueError): validate_map(SemanticMap.model_validate(data), ['other'])
    data['omitted'] = [{'source_id': 'p0001', 'reason': 'Wrong'}]
    repaired = SemanticMap.model_validate(data)
    validate_map(repaired, ['p0001'])
    assert repaired.omitted == [] and repaired._retained_ids == ['p0001']


@pytest.mark.parametrize('event_count', [1, 5, 28, 100])
@pytest.mark.parametrize('slide_count', [1, 6, 26, 100])
def test_semantic_slots_cover_every_event_in_order_before_generation(event_count, slide_count):
    events = [{'id': f'e{i:04d}', 'importance': ['high', 'medium', 'low'][i % 3], 'summary': 'Topic'} for i in range(event_count)]
    slots = allocate_events(events, slide_count)
    linked = [eid for slot in slots for eid in slot['event_ids']]
    assert len(slots) == slide_count and all(slot['event_ids'] for slot in slots)
    assert set(linked) == {event['id'] for event in events}
    assert linked == sorted(linked)
    # Transport/text sizes cannot turn into slide boundaries.
    assert slots == allocate_events([{**event, 'summary': 'A long chapter ' * 1000} for event in events], slide_count)


@pytest.mark.parametrize('mode,extra,bounds', [('exact', {}, (26, 26)), ('target', {'tolerance': 3}, (23, 29)), ('auto', {'min_slides': 15, 'max_slides': 30}, (15, 30))])
def test_count_modes(brief, mode, extra, bounds):
    assert count_bounds(Brief.model_validate({**brief, 'slide_count': 26, 'slide_count_mode': mode, **extra})) == bounds
    with pytest.raises(ValidationError): Brief.model_validate({**brief, 'min_slides': 40, 'max_slides': 10})


async def test_analysis_checkpoint_resume_and_local_content(brief):
    request = Brief.model_validate({**brief, 'source_text': '\n'.join(f'Раздел {i}. ' + 'Учебный материал. ' * 75 for i in range(20)), 'slide_count': 12})
    calls = []
    class Recorder(MockProvider):
        async def planning(self, task, messages, schema, validate, **kwargs):
            calls.append(task)
            return await super().planning(task, messages, schema, validate, **kwargs)
    artifacts = {}; saves = []
    planner = Planner(Recorder(), request, artifacts, lambda: saves.append(json.dumps(artifacts)), 8192, 4096, 10)
    plan = await planner.run()
    analysis_calls = calls.count('analysis')
    assert analysis_calls > 1 and saves
    assert len(plan['slides']) == 12
    assert plan['coverage']['linked_chunks'] == plan['coverage']['total_chunks']
    await Planner(Recorder(), request, artifacts, lambda: None, 8192, 4096, 10).run()
    assert calls.count('analysis') == analysis_calls
    messages = planned_outline_messages(request, plan, source_chunks(request), 0, 3, [], 8192, 4096)
    payload = json.loads(messages[-1]['content'])
    assert 'source_text' not in payload and 'source_excerpt' not in payload
    assert request.source_text not in messages[-1]['content']
    assert input_tokens(messages) + 4096 <= 8192


def test_coverage_repair_only_resends_missing_evidence():
    original = prompt('analysis', {'language': 'ru', 'source': [{'id': 'p0001', 'text': 'ALREADY_ANALYZED ' * 1000}, {'id': 'p0002', 'text': 'MISSING_HOMEWORK'}]})
    raw = json.dumps({'events': [{'title': 'Topic', 'summary': 'A preserved fact', 'kind': 'topic', 'importance': 'high', 'source_ids': ['p0001'], 'must_keep': ['Preserve this caveat']}], 'omitted': []})
    repaired = planning_repair('analysis', original, raw, ValueError('Missing p0002'), 8192, 4096)
    payload = json.loads(repaired[-1]['content'])
    assert [c['id'] for c in payload['source']] == ['p0002']
    assert 'ALREADY_ANALYZED' not in repaired[-1]['content']
    assert payload['previous_result']['events'][0]['must_keep'] == ['Preserve this caveat']
    assert input_tokens(repaired) + 4096 <= 8192


async def test_resume_keeps_successful_analysis_groups_after_failure(brief):
    request = Brief.model_validate({**brief, 'source_text': 'Материал и объяснение. ' * 1500})
    seen = []
    class StopAfterFirst(MockProvider):
        async def planning(self, task, messages, schema, validate, **kwargs):
            if task == 'analysis':
                if seen: raise RuntimeError('Interrupted analysis')
                seen.extend(c['id'] for c in json.loads(messages[-1]['content'])['source'])
            return await super().planning(task, messages, schema, validate, **kwargs)
    artifacts = {}
    with pytest.raises(RuntimeError, match='Interrupted analysis'):
        await Planner(StopAfterFirst(), request, artifacts, lambda: None, 8192, 4096, 10).run()
    assert artifacts['planning_partial']['analyzed'] == len(seen) > 0
    resumed = []
    class Recorder(MockProvider):
        async def planning(self, task, messages, schema, validate, **kwargs):
            if task == 'analysis': resumed.extend(c['id'] for c in json.loads(messages[-1]['content'])['source'])
            return await super().planning(task, messages, schema, validate, **kwargs)
    plan = await Planner(Recorder(), request, artifacts, lambda: None, 8192, 4096, 10).run()
    assert not set(seen) & set(resumed)
    assert plan['coverage']['linked_chunks'] == plan['coverage']['total_chunks']


@pytest.mark.parametrize('mode,options', [('exact', {}), ('target', {'tolerance': 1}), ('auto', {'min_slides': 2, 'max_slides': 4})])
def test_persisted_plan_count_evidence_api_and_ir(client, app, brief, mode, options):
    source = '\n\n'.join(f'Учебный раздел {i}. ' + 'Пример и объяснение. ' * 25 for i in range(6))
    request = {**brief, 'source_text': source, 'slide_count': 7, 'slide_count_mode': mode, **options}
    pid = client.post('/api/projects', json=request).json()['id']
    client.post(f'/api/projects/{pid}/generate')
    run = wait_run(client, pid, timeout=30)
    assert run['status'] == 'completed', run
    detail = client.get(f'/api/runs/{run["id"]}/plan').json()
    plan = detail['plan']; count = plan['slide_count']
    assert (count == 7 if mode == 'exact' else 6 <= count <= 8 if mode == 'target' else 2 <= count <= 4)
    project = client.get(f'/api/projects/{pid}').json()
    assert len(project['presentation']['slides']) == run['planned_slide_count'] == count
    assert project['brief']['slide_count'] == 7
    assert [s['source_chunk_ids'] for s in project['presentation']['slides']] == [s['source_ids'] for s in plan['slides']]
    assert all(b['mode'] in ('semantic_plan', 'semantic_summary') for b in detail['source_batches'])
    assert detail['metrics']['totals']['prompt_tokens'] is None  # MOCK never invents usage
    chunk = plan['source'][0]
    assert client.get(f'/api/runs/{run["id"]}/source/{chunk["id"]}').json()['text'] == source[chunk['start']:chunk['end']]
    assert client.get(f'/api/runs/{run["id"]}/source/p9999').status_code == 404
    assert client.get('/api/runs/00000000-0000-0000-0000-000000000000/plan').status_code == 404


def test_failed_planner_does_not_replace_presentation(client, app, generated):
    brief = {**generated['brief'], 'source_text': 'Полная лекция для анализа и примеры.', 'revision': generated['revision']}
    client.put(f'/api/projects/{generated["id"]}/brief', json=brief)
    class Broken(MockProvider):
        async def planning(self, *args, **kwargs): raise RuntimeError('Planner failed explicitly')
    app.state.pipeline.registry.providers['mock'] = Broken()
    client.post(f'/api/projects/{generated["id"]}/generate')
    run = wait_run(client, generated['id'])
    assert run['status'] == 'failed' and run['stage'] == 'plan'
    assert client.get(f'/api/projects/{generated["id"]}').json()['presentation'] == generated['presentation']
