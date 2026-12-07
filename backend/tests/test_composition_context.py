"""Immutable source/resource views and adapter parity without new model calls."""
from dataclasses import FrozenInstanceError
import pytest
from app.composition_context import build_context, CompositionBudgets
from app.layout_strategies import ClassicStrategy, EditorialStrategy
from app.measured_composition import compose
from app.typography_engine import choose
from app.fonts import FontStore
from test_typography import owned


def test_context_isolated_from_caller_and_accessor_mutation(tmp_path):
    store, deck, spec, profile, policy, _ = owned(tmp_path, 2)
    try:
        fonts = FontStore(store).loader(str(deck.project_id)); source = deck.slides[0]
        context = build_context(deck, source, preferred=spec, policy=policy, design=profile, font_loader=fonts)
        fingerprint = context.source.sha256; source.elements[0].text = 'Caller edit'
        local = context.source.copy(); local.elements[0].text = 'Accessor edit'
        assert context.source.sha256 == fingerprint and context.source.copy().elements[0].text != 'Accessor edit'
        with pytest.raises(FrozenInstanceError): context.position = 2
        assert context.resources.embedded_faces_only and all(r.sha256 for r in context.resources.items)
        with pytest.raises(ValueError): CompositionBudgets(candidates=7)
    finally: store.engine.dispose()


def test_functional_classic_adapter_keeps_exact_native_choice(tmp_path):
    store, deck, spec, profile, policy, _ = owned(tmp_path, 2)
    try:
        fonts = FontStore(store).loader(str(deck.project_id)); source = deck.slides[0]
        expected, report = choose(deck, source, spec, profile, font_loader=fonts, policy=policy)
        from app.typography_engine import checkpoint_hash
        assert report['input_sha256']==checkpoint_hash(source,spec,profile,policy)
        context = build_context(deck, source, preferred=spec, policy=policy, design=profile, font_loader=fonts)
        strategy = ClassicStrategy(); proposals = strategy.propose(context)
        assert strategy.eligible(context) and 1 <= len(proposals) <= 6
        initial = strategy.initial_geometry(context, proposals[0]); assert initial.slide.id == source.id
        actual, result = compose(context, strategy)
        assert actual.model_dump(mode='json') == expected.model_dump(mode='json')
        assert result['score'] == report['score']
        assert strategy.diagnostics(context)['source_sha256'] == context.source.sha256
        assert EditorialStrategy().quality.id != strategy.quality.id
    finally: store.engine.dispose()
