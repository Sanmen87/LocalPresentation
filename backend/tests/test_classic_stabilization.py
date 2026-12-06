"""Actual retained provider failure, exercised without another Gemma call."""
from app.art_engine import choose
from app.experimental_engine import choose_slide
from stabilization_fixture import frozen_case


def test_frozen_gemma_vertical_timeline_reaches_editorial_without_collisions(tmp_path):
    store, deck, specs, profile, policy, fonts = frozen_case(tmp_path / 'owned')
    try:
        source = deck.slides[0]
        result, report = choose(deck, source, specs[0], profile, font_loader=fonts, policy=policy)
        assert any(c['valid'] for c in report['candidates'])
        assert report['candidate_count'] <= 6 and report['measurement_rounds'] == 2
        old = {e.id: (e.text, e.group_id, e.connector_from, e.connector_to) for e in source.elements}
        assert all(old[e.id] == (e.text, e.group_id, e.connector_from, e.connector_to) for e in result.elements if e.id in old)
        selected, editorial = choose_slide(deck, result, 0, font_loader=fonts, policy=policy)
        assert selected.id == result.id and not editorial['fallback']
    finally:
        store.engine.dispose()
