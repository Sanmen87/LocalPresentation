"""Additive run/checkpoint contracts; old recorded runs keep their old hashes."""
from pathlib import Path
from app.composition_context import build_context, canonical, digest
from app.composition_measurement import implementation_signature
from app.measured_composition import CORE_REVISION

RUN_CONTRACT = 'shared-composition-run.v1'


def implementation_sha256():
    root=Path(__file__).parent
    files=('composition_context.py','layout_strategies.py','measured_composition.py','composition_checkpoints.py',
        'typography_engine.py','typography_layout.py','typography_scoring.py','composition_layouts.py','composition.py',
        'composition_qa.py','preservation.py','experimental_engine.py','experimental_layout.py','experimental_quality.py',
        'art_engine.py','art_direction.py','visual_grammar.py','director_layout.py','media_composition.py','alpha_geometry.py',
        'pipeline.py','schemas.py','typography_contracts.py','design_system.py','art_contracts.py','canvas.py','page_composition.py','page_seed.py','page_pipeline.py','rich_components.py','rich_strategy.py')
    return digest(implementation_signature().encode()+b''.join((root/name).read_bytes() for name in files))


def run_contract():
    return {'version':RUN_CONTRACT,'engine_revision':CORE_REVISION,'implementation_sha256':implementation_sha256()}


def verify_run(recorded):
    if recorded != run_contract():
        raise ValueError('Shared composition implementation changed; restore the recorded implementation before resume')


def identity(deck, source, *, policy, phase, position, preferred=None, design=None, previous=None, image_loader=None, font_loader=None):
    from app.layout_strategies import ClassicStrategy,EditorialStrategy
    if deck.canvas:
        from app.page_composition import CanvasStrategy
        from app.rich_strategy import RichStrategy
        strategy=RichStrategy() if phase=='rich' else CanvasStrategy('editorial' if phase=='editorial' else 'classic')
    else:strategy=EditorialStrategy() if phase=='editorial' else ClassicStrategy()
    context=build_context(deck,source,policy=policy,preferred=preferred,design=design,position=position,
        previous=previous,image_loader=image_loader,font_loader=font_loader)
    context=strategy.normalize_context(context)
    # Director Classic ranks using this selected prefix; it is a dependency,
    # not a second content source. Editorial uses its recorded compact neighbor.
    history=[s.model_dump(mode='json') for s in deck.slides[max(0,position-2):position]] if phase=='classic' else None
    return {**run_contract(),'phase':phase,'context':strategy.diagnostics(context),
        'theme_sha256':digest(canonical(deck.theme.model_dump(mode='json'))),
        'history_sha256':digest(canonical(history))}


def verify_identity(recorded, current):
    if recorded != current:
        raise ValueError('Composition checkpoint source/policy/resources/neighbor or implementation changed')
