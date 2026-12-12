"""Opt-in measured Editorial/Rich composition without direct LLM, GPU or raster-only output."""
from __future__ import annotations
import hashlib
import json
import time
import asyncio
from app.composition_qa import assess as hard_assess
from app.experimental_layout import VERSION, prepare, strategies, adapt, preserve_user_objects
from app.experimental_quality import assess as quality_assess, pareto_flags
from app.schemas import Presentation, Slide
from app.typography_contracts import TypographyPolicy
from app.typography_policy import policy as default_policy

ORIGINAL_MARGIN = 1.5

def effective_policy(policy):
    result=policy.model_copy(deep=True)
    cta=result.roles['call_to_action']
    cta.preferred=min(cta.maximum,max(cta.preferred,68))
    return result


def input_hash(slide, policy):
    payload = {'version': VERSION if policy.version=='2.0' else 'canvas-editorial.v1', 'slide': slide.model_dump(mode='json'), 'typography_policy': (effective_policy(policy) if policy.version=='2.0' else policy).model_dump(mode='json')}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def validate_partial(deck, saved, policy, recorded_version):
    expected_engine=recorded_version if deck.canvas and recorded_version in ('canvas-editorial.v1','canvas-rich.v1') else VERSION
    if recorded_version != expected_engine:raise ValueError('Experimental engine version changed; restore the recorded implementation before resume')
    if len(saved)>len(deck.slides):raise ValueError('Experimental checkpoint has more slides than its authoritative input')
    for index,entry in enumerate(saved):
        source=deck.slides[index]
        if entry['input_sha256']!=input_hash(source,policy) or entry['input']!=source.model_dump(mode='json'):
            raise ValueError('Experimental checkpoint differs from the authoritative compose input')
        from app.canvas import CanvasContext
        selected=Slide.model_validate(entry['slide'],context={'canvas':CanvasContext.from_presentation(deck)})
        expected=expected_engine
        if selected.id!=source.id or entry['report'].get('version')!=expected:
            raise ValueError('Experimental checkpoint identity/version changed')


async def choose_slide_async(*args, **kwargs):
    # Cancelling to_thread cannot stop Chromium's thread. Drain this one bounded
    # CPU measurement before acknowledging cancellation/resume; it writes no DB.
    worker=asyncio.create_task(asyncio.to_thread(choose_slide,*args,**kwargs))
    try:return await asyncio.shield(worker)
    except asyncio.CancelledError:
        try:await worker
        except Exception:pass
        raise


def choose_slide(deck, source, position, image_loader=None, font_loader=None, policy=None, previous=None, capture=None,*,measurement_session=None,strict_core=False,design_mode='editorial'):
    if deck.canvas:
        from app.canvas import CanvasContext
        from app.page_composition import CanvasStrategy,page_policy
        from app.rich_strategy import RichStrategy
        from app.composition_context import build_context
        from app.measured_composition import compose
        rules=page_policy(CanvasContext.from_presentation(deck),policy.profile if policy else 'educational')
        context=build_context(deck,source,policy=rules,position=position,previous=previous,image_loader=image_loader,font_loader=font_loader)
        strategy=RichStrategy() if design_mode=='rich' else CanvasStrategy('editorial')
        return compose(context,strategy,capture=capture,session=measurement_session)
    policy = effective_policy(policy or (TypographyPolicy.model_validate_json(deck.generation['typography_policy'])
        if deck.generation.get('typography_policy') else default_policy()))
    from app.composition_context import build_context
    from app.layout_strategies import EditorialStrategy
    from app.measured_composition import compose
    context=build_context(deck,source,policy=policy,position=position,previous=previous,image_loader=image_loader,font_loader=font_loader)
    # Old recorded runs retain the accepted post-Classic fallback contract.
    # New versioned runs request strict_core and never publish an unvalidated source.
    return compose(context,EditorialStrategy(),capture=capture,session=measurement_session,strict=strict_core)


def select_editorial(context,strategy,batch,started,cpu,capture=None):
    from app.measured_composition import CORE_REVISION, measurement_facts
    deck,source,position,policy,previous=context.deck.copy(),context.source.copy(),context.position,context.typography.copy(),context.neighbor()
    summary={'version':VERSION,'input_sha256':input_hash(source,policy),'slide_id':str(source.id),
        'slide_position':position+1,'model_calls':0,'gpu_calls':0}
    valid=[];reports=[]
    for item in batch.candidates:
        candidate,rows,plan=item.slide,item.rows,item.plan
        report={'strategy':item.proposal.label,'valid':False,'critical':['not_measured'],
            'spec':candidate.composition.model_dump(mode='json') if candidate.composition else None}
        if item.error:
            report.update(critical=['geometry_validation'],error=item.error)
        else:
            try:
                gate=item.gate;quality=quality_assess(candidate,rows,plan,gate,previous)
                report.update(valid=not gate['critical'],critical=gate['critical'],warnings=gate['warnings'],quality=quality,score=quality['score'],
                    hard_checks={'occupancy':gate['occupancy'],'minimum_body_font':gate['minimum_body_font']})
                if report['valid']:valid.append((quality['score'],len(valid),candidate,report))
            except ValueError as error:
                report.update(valid=False,critical=['geometry_validation'],error=str(error)[:500])
        reports.append(report)
    reports += [{'strategy':proposal.label,'valid':False,'critical':['geometry_validation'],'error':error} for proposal,error in batch.failures]
    if capture and batch.optimized:capture(batch.optimized,reports,batch.measurements)
    summary.update(batch.instrumentation)
    summary['shared_core']={'version':CORE_REVISION,'context':strategy.diagnostics(context),
        'measurements':measurement_facts(batch)}
    margin=strategy.quality.original_margin
    for strategy, pareto in pareto_flags(reports).items():
        next(r for r in reports if r['strategy'] == strategy)['pareto'] = pareto
    summary.update(candidates=reports, candidate_count=len(reports),
        seconds=round(time.perf_counter() - started, 4), cpu_seconds=round(time.process_time() - cpu, 4))
    if not valid:
        summary.update(fallback=True, selected_strategy='baseline_fallback', selected=source.composition.model_dump(mode='json') if source.composition else None,
            warning='No experimental candidate passed the existing hard gates; original slide retained.')
        return source.model_copy(deep=True), summary
    _, _, selected, selected_report = max(valid, key=lambda item: (item[0], -item[1]))
    original = next((item for item in valid if item[3]['strategy'] == 'original'), None)
    selection_reason = 'highest_measured_editorial_score'
    if selected_report['strategy'] == 'original':
        selection_reason = 'original_highest_score'
    elif original and selected_report['score'] < original[3]['score'] + margin:
        _, _, selected, selected_report = original
        selection_reason = 'original_preserved_without_meaningful_score_improvement'
    # Keep the selected and the original native option even when three other
    # candidates rank above the conservative original-margin choice.
    ranked=sorted(valid,key=lambda item:item[0],reverse=True)
    retained=[next(item for item in valid if item[2] is selected)]
    if original and original[2] is not selected:retained.append(original)
    for item in ranked:
        if all(item[2] is not old[2] for old in retained):retained.append(item)
        if len(retained)==3:break
    alternatives=[{'strategy':r['strategy'],'score':score,'quality':r['quality'],'slide':candidate.model_dump(mode='json')} for score,_,candidate,r in retained]
    summary.update(fallback=False, selected_strategy=selected_report['strategy'], selected=selected.composition.model_dump(mode='json') if selected.composition else None,
        score=selected_report['score'], quality=selected_report['quality'], selection_reason=selection_reason,
        source_intent=selected_report['quality']['intent'], alternatives=alternatives)
    summary['original_comparison']={'margin':margin,'original_score':original[0] if original else None,'best_valid_score':max(v[0] for v in valid)}
    return Slide.model_validate(selected.model_dump(mode='json')), summary


def _profile(deck):
    from app.design_system import profile_from_deck
    return profile_from_deck(deck)


def redesign(deck, image_loader=None, font_loader=None, capture=None):
    original = Presentation.model_validate(deck.model_dump(mode='json'))
    result = original.model_copy(deep=True)
    policy = TypographyPolicy.model_validate_json(original.generation['typography_policy']) if original.generation.get('typography_policy') else default_policy()
    reports = []
    previous = None
    started = time.perf_counter()
    cpu = time.process_time()
    for index, source in enumerate(original.slides):
        selected, report = choose_slide(result, source, index, image_loader, font_loader, policy, previous, capture)
        result.slides[index] = selected
        previous = {'strategy': report['selected_strategy'], 'intent': report.get('source_intent'),
            'icons': [e.icon_id for e in selected.elements if e.kind == 'icon']}
        reports.append(report)
    version='canvas-editorial.v1' if result.canvas else VERSION
    result.generation['experimental_design_version'] = version
    return result, {'version': version, 'slides': reports, 'candidate_count': sum(r['candidate_count'] for r in reports),
        'fallbacks': [r['slide_position'] for r in reports if r['fallback']],
        'seconds': round(time.perf_counter() - started, 4), 'cpu_seconds': round(time.process_time() - cpu, 4),
        'model_calls': 0, 'gpu_calls': 0,
        'limitations': ['Scores are explainable heuristics, not a substitute for individual and whole-deck visual review.']}
