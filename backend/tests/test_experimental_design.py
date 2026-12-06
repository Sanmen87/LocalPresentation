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


@pytest.mark.parametrize('index,position', [(1, 1), (2, 1), (4, 1), (6, 1), (7, 1), (8, 1)])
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
    assert any(r['strategy'] == 'original' for r in report['candidates'])
    assert 1 <= len(report['alternatives']) <= 3
    assert all(a['slide']['id'] == str(source.id) and a['quality']['intent'] for a in report['alternatives'])
    assert all(r['valid'] or r['critical'] for r in report['candidates'])
    assert export_pdf(deck.model_copy(update={'slides': [result]}),
        font_loader=FontStore(store).loader(str(deck.project_id))).startswith(b'%PDF')
    if index == 1:
        title = next(e for e in result.elements if e.role == 'title')
        body = next(e for e in result.elements if e.role == 'body')
        assert report['source_intent'] == 'title-first' and title.font_size >= body.font_size
        assert any(r['strategy'] == 'title-focus' for r in report['candidates'])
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
    from app.schemas import Element, AdaptiveCompositionSpec
    store, deck, _, _, policy, _ = owned(tmp_path, 2)
    source = deck.slides[0]
    source.composition = AdaptiveCompositionSpec(visual_emphasis='media')
    source.elements.append(Element(kind='image', x=800, y=200, width=400, height=300,
        image_prompt='Owned experimental media placeholder'))
    result, report = choose_slide(deck, source, 0,
        font_loader=FontStore(store).loader(str(deck.project_id)), policy=policy)
    source_integrity(source, result)
    image = next(e for e in result.elements if e.kind == 'image')
    assert image.image_prompt == 'Owned experimental media placeholder'
    assert report['source_intent'] == 'media-first'
    assert report['selected_strategy'].startswith('media-hero')
    assert image.height == 720 and image.width >= 500
    store.engine.dispose()


def test_original_candidate_is_retained_without_a_meaningful_improvement(tmp_path, monkeypatch):
    import app.experimental_engine as engine
    from app.experimental_quality import WEIGHTS
    from app.typography_engine import choose as measured_baseline
    store, deck, spec, profile, policy, _ = owned(tmp_path, 0)
    source, _ = measured_baseline(deck, deck.slides[0], spec, profile,
        font_loader=FontStore(store).loader(str(deck.project_id)), policy=policy)
    deck.slides[0] = source
    def scores(slide, measurements, plan, gate, previous=None):
        score = 80 if plan['strategy'] == 'original' else 81
        return {'score': score, 'components': {key: 1 for key in WEIGHTS}, 'intent': plan['intent']}
    monkeypatch.setattr(engine, 'quality_assess', scores)
    result, report = choose_slide(deck, source, 0,
        font_loader=FontStore(store).loader(str(deck.project_id)), policy=policy)
    assert report['selected_strategy'] == 'original'
    assert report['selection_reason'] == 'original_preserved_without_meaningful_score_improvement'
    assert [(e.id, e.x, e.y, e.width, e.height, e.font_size) for e in result.elements] == [
        (e.id, e.x, e.y, e.width, e.height, e.font_size) for e in source.elements]
    store.engine.dispose()


def test_vertical_process_connectors_follow_the_icon_spine(tmp_path):
    from app.experimental_layout import prepare
    from app.visual import connector_points
    from uuid import uuid4
    from app.schemas import Element
    store, deck, _, _, policy, _ = owned(tmp_path, 6)
    source = deck.slides[0]
    nodes = [e for e in source.elements if e.kind == 'shape' and e.group_id]
    for index, node in enumerate(nodes):
        source.elements.append(Element(id=uuid4(), kind='icon', icon_id=f'step-{index + 1}', group_id=node.group_id,
            x=node.x, y=node.y, width=28, height=28))
    candidate, _ = prepare(source, 'process-vertical', 1, 3, policy)
    connectors = [e for e in candidate.elements if e.kind == 'connector']
    assert connectors and all(e.connector_anchor == 'left' for e in connectors)
    for connector in connectors:
        node = next(e for e in candidate.elements if e.id == connector.connector_from)
        icon = next(e for e in candidate.elements if e.kind == 'icon' and e.group_id == node.group_id)
        first_x = float(connector_points(connector, candidate.elements).split(' ', 1)[0].split(',')[0])
        assert first_x == node.x == icon.x + icon.width / 2
    from app.schemas import Presentation
    assert Presentation.model_validate(deck.model_copy(update={'slides': [candidate]}).model_dump(mode='json')).schema_version == '1.17'
    store.engine.dispose()


def test_quality_geometry_is_normalized_to_the_supplied_canvas():
    from uuid import uuid4
    from app.experimental_quality import assess
    from app.schemas import Slide, Element
    slide = Slide(title='Portable geometry', layout='custom', semantic_kind='callout', elements=[
        Element(id=uuid4(), kind='text', role='title', x=64, y=80, width=800, height=80, text='Question', font_size=64),
        Element(id=uuid4(), kind='text', role='body', x=120, y=300, width=900, height=100, text='Statement', font_size=56)])
    def measure(scale):
        candidate = slide.model_copy(deep=True)
        for e in candidate.elements:
            e.x *= scale; e.y *= scale; e.width *= scale; e.height *= scale
        rows = [{'id': str(e.id), 'kind': 'text', 'caption': False, 'painted_area': 1000 * scale * scale,
            'line_count': 1, 'characters': len(e.text)} for e in candidate.elements]
        plan = {'strategy': 'statement-offset', 'intent': 'statement-first', 'statement': True, 'groups': [],
            'canvas_width': 1280 * scale, 'canvas_height': 720 * scale}
        return assess(candidate, rows, plan, {})
    small = measure(.5)
    full = measure(1)
    assert small['occupied_fraction'] == full['occupied_fraction']
    assert small['components']['optical_balance'] == full['components']['optical_balance']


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
    assert deck['generation']['experimental_design_version'] == 'kimi-editorial-v1.1'
    assert len(report['slides']) == len(deck['slides'])
    assert report['model_calls'] == report['gpu_calls'] == 0
    assert seen.count(seen[0]) == 1
    assert all(r['input_sha256'] for r in report['slides'])
