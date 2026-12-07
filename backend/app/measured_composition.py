"""Shared entry point; adapter parity precedes mechanical extraction."""
from __future__ import annotations
from app.composition_context import CompositionContext, build_context
from app.layout_strategies import LayoutStrategy, EditorialStrategy
from app.schemas import Presentation


def compose(context: CompositionContext, strategy: LayoutStrategy, *, capture=None):
    # Phase 4.7.1 delegates the unchanged execution mechanics. Proposals and
    # adaptation hooks are functional adapters, not a second geometry engine.
    return strategy.execute_legacy(context, capture)


def editorial_deck(deck, image_loader=None, font_loader=None, capture=None):
    import time
    from app.experimental_engine import VERSION
    from app.typography_contracts import TypographyPolicy
    from app.typography_policy import policy as default_policy
    original = Presentation.model_validate(deck.model_dump(mode='json'))
    result = original.model_copy(deep=True)
    policy = TypographyPolicy.model_validate_json(original.generation['typography_policy']) if original.generation.get('typography_policy') else default_policy()
    reports = []; previous = None; start = time.perf_counter(); cpu = time.process_time()
    for index, source in enumerate(original.slides):
        context = build_context(result, source, policy=policy, position=index, previous=previous,
                                image_loader=image_loader, font_loader=font_loader)
        selected, report = compose(context, EditorialStrategy(), capture=capture)
        result.slides[index] = selected
        previous = {'strategy': report['selected_strategy'], 'intent': report.get('source_intent'),
                    'icons': [e.icon_id for e in selected.elements if e.kind == 'icon']}
        reports.append(report)
    result.generation['experimental_design_version'] = VERSION
    return result, {'version': VERSION, 'slides': reports, 'candidate_count': sum(r['candidate_count'] for r in reports),
        'fallbacks': [r['slide_position'] for r in reports if r['fallback']],
        'seconds': round(time.perf_counter()-start, 4), 'cpu_seconds': round(time.process_time()-cpu, 4),
        'model_calls': 0, 'gpu_calls': 0,
        'limitations': ['Scores are explainable heuristics, not a substitute for individual and whole-deck visual review.']}
