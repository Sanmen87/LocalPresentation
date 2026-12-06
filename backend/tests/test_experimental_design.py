import json
from collections import Counter
import pytest

from app.experimental_engine import choose_slide
from app.fonts import FontStore
from app.renderers.engine import export_pdf
from app.schemas import Brief, DesignSelection
from conftest import wait_run
from test_typography import owned
from test_visual import approved


def source_integrity(before, after):
    assert Counter(e.text for e in before.elements if e.kind == 'text') == Counter(e.text for e in after.elements if e.kind == 'text')
    assert {(e.id, e.kind, e.group_id, e.shape_purpose, e.connector_from, e.connector_to, e.font_asset_id)
        for e in before.elements} == {(e.id, e.kind, e.group_id, e.shape_purpose, e.connector_from, e.connector_to, e.font_asset_id)
        for e in after.elements}


@pytest.mark.parametrize('index,position', [(2, 1), (4, 1), (6, 1), (7, 1), (8, 1)])
def test_editorial_engine_measures_distinct_strategies_and_preserves_native_ir(tmp_path, index, position):
    store, deck, _, _, policy, _ = owned(tmp_path, index)
    source = deck.slides[0]
    result, report = choose_slide(deck, source, position,
        font_loader=FontStore(store).loader(str(deck.project_id)), policy=policy)
    source_integrity(source, result)
    assert not report['fallback'], [(r['strategy'], r['critical']) for r in report['candidates']]
    assert 1 <= report['candidate_count'] <= 6
    assert report['browser_sessions'] == 1 and report['measurement_rounds'] == 2
    assert report['model_calls'] == report['gpu_calls'] == 0
    assert all(r['valid'] or r['critical'] for r in report['candidates'])
    assert export_pdf(deck.model_copy(update={'slides': [result]}),
        font_loader=FontStore(store).loader(str(deck.project_id))).startswith(b'%PDF')
    if index == 2:
        original = next(e for e in source.elements if e.role == 'body')
        emphasis = next(e for e in result.elements if e.id == original.id)
        assert emphasis.font_size > original.font_size
    if index == 4:
        peers = [e.font_size for e in result.elements if e.group_id and e.text_style and e.text_style.role in ('body', 'body_large')]
        assert len(set(peers)) <= 1
    if index == 6:
        assert report['selected_strategy'].startswith('process')
        assert all(e.width >= 48 for e in result.elements if e.kind == 'icon')
        area = sum(e.width * e.height for e in result.elements if e.shape_purpose in ('diagram_node', 'semantic_container'))
        original_area = sum(e.width * e.height for e in source.elements if e.shape_purpose in ('diagram_node', 'semantic_container'))
        assert area >= original_area
    if index == 8:
        metric = next(e for e in result.elements if e.role == 'body')
        assert metric.text_style.role == 'metric' and metric.font_size >= 96
    store.engine.dispose()


def test_editorial_engine_preserves_existing_media_and_alpha_contract(tmp_path):
    from uuid import uuid4
    from app.schemas import Element
    store, deck, _, _, policy, _ = owned(tmp_path, 2)
    source = deck.slides[0]
    source.elements.append(Element(kind='image', x=800, y=200, width=400, height=300,
        image_prompt='Owned experimental media placeholder'))
    result, report = choose_slide(deck, source, 0,
        font_loader=FontStore(store).loader(str(deck.project_id)), policy=policy)
    source_integrity(source, result)
    image = next(e for e in result.elements if e.kind == 'image')
    assert image.image_prompt == 'Owned experimental media placeholder'
    assert report['selected_strategy'].startswith('media-hero')
    assert image.height == 720 and image.width >= 500
    store.engine.dispose()


def test_experimental_flag_defaults_off_and_requires_the_typed_design_stack(client, brief):
    assert Brief.model_validate(brief).experimental_design == 'legacy'
    assert DesignSelection().experimental_design == 'legacy'
    project = approved(client, brief)
    response = client.post(f'/api/projects/{project["id"]}/design', json={
        'revision': project['revision'], 'design': {'experimental_design': 'kimi-editorial-v1'}})
    assert response.status_code == 409


def test_experimental_workflow_checkpoints_resume_and_publishes_report(client, app, brief, monkeypatch):
    import app.experimental_engine as engine
    project = approved(client, brief)
    pid = project['id']
    actual = engine.choose_slide
    seen = []
    interrupted = False

    def interrupt(deck, source, *args, **kwargs):
        nonlocal interrupted
        seen.append(str(source.id))
        if len(seen) == 2 and not interrupted:
            interrupted = True
            raise ValueError('Owned experimental interruption')
        return actual(deck, source, *args, **kwargs)

    monkeypatch.setattr(engine, 'choose_slide', interrupt)
    response = client.post(f'/api/projects/{pid}/design', json={'revision': project['revision'], 'design': {
        'semantic_design': True, 'composition_engine': 'v2', 'typography_engine': 'v2',
        'art_direction_engine': 'v1', 'experimental_design': 'kimi-editorial-v1', 'include_images': False}})
    assert response.status_code == 202, response.text
    run = wait_run(client, pid, 90)
    assert run['status'] == 'failed' and run['stage'] == 'experimental_design', run
    assert client.post(f'/api/runs/{run["id"]}/resume').status_code == 202
    final = wait_run(client, pid, 90)
    assert final['status'] == 'completed', final
    deck = client.get(f'/api/projects/{pid}').json()['presentation']
    report = client.get(f'/api/runs/{final["id"]}/visual').json()['experimental_design_report']
    assert deck['generation']['experimental_design_version'] == 'kimi-editorial-v1'
    assert len(report['slides']) == len(deck['slides'])
    assert report['model_calls'] == report['gpu_calls'] == 0
    assert seen.count(seen[0]) == 1
    assert all(r['input_sha256'] for r in report['slides'])
