"""Shared entry point; adapter parity precedes mechanical extraction."""
from __future__ import annotations
from app.composition_context import CompositionContext, build_context
from app.layout_strategies import LayoutStrategy, EditorialStrategy
from app.schemas import Presentation
from dataclasses import dataclass

CORE_REVISION = 'shared-measured-composition.v1'


class CompositionFailure(ValueError):
    def __init__(self, message, report):
        super().__init__(message)
        self.report=report


async def bounded_call(function, *args, **kwargs):
    """Drain the one in-flight CPU/browser call before cancellation is acknowledged."""
    import asyncio
    worker=asyncio.create_task(asyncio.to_thread(function,*args,**kwargs))
    try:return await asyncio.shield(worker)
    except asyncio.CancelledError:
        try:await worker
        except Exception:pass
        raise


@dataclass
class MeasuredCandidate:
    slide: object
    plan: dict
    proposal: object
    rows: list
    gate: dict | None
    error: str | None = None


@dataclass
class CandidateBatch:
    candidates: list
    failures: list
    optimized: list
    measurements: list
    instrumentation: dict


def measurement_facts(batch):
    """One compact columnar copy of actual final measurements, no native IR copy."""
    columns=('id','caption','kind','x','y','width','height','scroll_height','scroll_width',
             'client_height','client_width','painted_area','line_count','max_line_width','characters')
    return {'version':'final-geometry-facts.v1','columns':list(columns),
        'candidates':[{'candidate':item.proposal.label,'rows':[[row.get(key) for key in columns] for row in item.rows]}
                      for item in batch.candidates]}


def evaluate(context, strategy, *, session=None):
    """Shared mechanics only: bounded preparation, measurement and mandatory QA.

    Strategy quality scores are deliberately absent. Restoration happens inside
    the adapters before both probe and final geometry measurements, never after QA.
    """
    from app.composition_measurement import measure, MeasurementSession
    from app.composition_qa import assess
    from app.schemas import Slide, ArtisticCompositionSpec
    prepared, failures = [], []
    for proposal in strategy.propose(context)[:context.budgets.candidates]:
        try:
            item = strategy.initial_geometry(context, proposal)
            # Classic's intrinsic draft may extend beyond the canvas until the
            # measured adaptation packs variable-height groups. It is never a
            # trusted original or output; validate the adapted native IR below.
            prepared.append(item)
        except ValueError as error:
            failures.append((proposal, str(error)[:500]))
    if not prepared:
        return CandidateBatch([], failures, [], [], dict(browser_sessions=0, browser_passes=0, measurement_rounds=0, font_probes=0))
    if context.budgets.measurement_rounds < 2 or context.budgets.font_probes < 6:
        raise ValueError('This measurement revision requires two rounds and six size probes')
    resources=context.resources
    optimized, rows, _, instrumentation = measure(context.deck.copy(), [p.slide for p in prepared], [p.plan for p in prepared],
        context.typography.copy(), lambda s,p,m,r: strategy.adapt(context,s,p,m),
        resources.image_loader, resources.font_loader,
        session=session or MeasurementSession(context.budgets.cache_bytes), context=context)
    candidates=[]
    for index,(slide, measured, item) in enumerate(zip(optimized, rows, prepared)):
        try:
            if str(index) in instrumentation.get('adaptation_errors',{}):raise ValueError(instrumentation['adaptation_errors'][str(index)])
            slide=Slide.model_validate(slide.model_dump(mode='json'),context={'canvas':context.canvas})
            preferred=context.preferred() or context.source.copy().composition or slide.composition or ArtisticCompositionSpec()
            checked=slide if slide.composition else slide.model_copy(update={'composition':preferred})
            gate=assess(context.deck.copy(),context.source.copy(),checked,context.design.copy(),measured,preferred,context.typography.copy(),resources.image_loader)
            candidates.append(MeasuredCandidate(slide,item.plan,item.proposal,measured,gate))
        except ValueError as error:
            candidates.append(MeasuredCandidate(slide,item.plan,item.proposal,measured,None,str(error)[:500]))
    instrumentation['browser_passes']=instrumentation['measurement_rounds']
    return CandidateBatch(candidates,failures,optimized,rows,instrumentation)


def compose(context: CompositionContext, strategy: LayoutStrategy, *, capture=None, session=None, strict=True):
    import time
    started=time.perf_counter();cpu=time.process_time()
    context=strategy.normalize_context(context)
    if strict and not strategy.eligible(context):
        raise CompositionFailure('Layout strategy is ineligible for this immutable semantic source',strategy.diagnostics(context))
    batch=evaluate(context,strategy,session=session)
    result,report=strategy.select(context,batch,started,cpu,capture)
    if strict and report.get('fallback'):
        raise CompositionFailure('No measured candidate passed mandatory hard gates; source was not published as a valid fallback',report)
    return result,report


def editorial_deck(deck, image_loader=None, font_loader=None, capture=None):
    import time
    from app.experimental_engine import VERSION
    from app.typography_contracts import TypographyPolicy
    from app.typography_policy import policy as default_policy
    original = Presentation.model_validate(deck.model_dump(mode='json'))
    result = original.model_copy(deep=True)
    policy = TypographyPolicy.model_validate_json(original.generation['typography_policy']) if original.generation.get('typography_policy') else default_policy()
    from app.composition_measurement import MeasurementSession
    session=MeasurementSession()
    reports = []; previous = None; start = time.perf_counter(); cpu = time.process_time()
    for index, source in enumerate(original.slides):
        context = build_context(result, source, policy=policy, position=index, previous=previous,
                                image_loader=image_loader, font_loader=font_loader)
        if result.canvas:
            from app.page_composition import CanvasStrategy
            strategy=CanvasStrategy('editorial')
        else:strategy=EditorialStrategy()
        selected, report = compose(context, strategy, capture=capture, session=session)
        result.slides[index] = selected
        previous = {'strategy': report['selected_strategy'], 'intent': report.get('source_intent'),
                    'icons': [e.icon_id for e in selected.elements if e.kind == 'icon']}
        reports.append(report)
    version='canvas-editorial.v1' if result.canvas else VERSION
    result.generation['experimental_design_version'] = version
    return result, {'version': version, 'slides': reports, 'candidate_count': sum(r['candidate_count'] for r in reports),
        'fallbacks': [r['slide_position'] for r in reports if r['fallback']],
        'seconds': round(time.perf_counter()-start, 4), 'cpu_seconds': round(time.process_time()-cpu, 4),
        'model_calls': 0, 'gpu_calls': 0,
        'limitations': ['Scores are explainable heuristics, not a substitute for individual and whole-deck visual review.']}
