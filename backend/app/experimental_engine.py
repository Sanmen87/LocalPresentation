"""Opt-in measured editorial composition without LLM, GPU or raster-only output."""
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
    payload = {'version': VERSION, 'slide': slide.model_dump(mode='json'), 'typography_policy': effective_policy(policy).model_dump(mode='json')}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def validate_partial(deck, saved, policy, recorded_version):
    if recorded_version != VERSION:raise ValueError('Experimental engine version changed; restore the recorded implementation before resume')
    if len(saved)>len(deck.slides):raise ValueError('Experimental checkpoint has more slides than its authoritative input')
    for index,entry in enumerate(saved):
        source=deck.slides[index]
        if entry['input_sha256']!=input_hash(source,policy) or entry['input']!=source.model_dump(mode='json'):
            raise ValueError('Experimental checkpoint differs from the authoritative compose input')
        selected=Slide.model_validate(entry['slide'])
        if selected.id!=source.id or entry['report'].get('version')!=VERSION:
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


def choose_slide(deck, source, position, image_loader=None, font_loader=None, policy=None, previous=None, capture=None):
    policy = effective_policy(policy or (TypographyPolicy.model_validate_json(deck.generation['typography_policy'])
        if deck.generation.get('typography_policy') else default_policy()))
    started = time.perf_counter()
    cpu = time.process_time()
    from app.alpha_geometry import masks_for
    baseline_masks=masks_for(source,image_loader)
    baseline_media_area=sum(baseline_masks[str(e.id)].histogram()[255] if str(e.id) in baseline_masks else e.width*e.height for e in source.elements if e.kind=='image')/(deck.width*deck.height)
    candidates, plans, reports, failures = [], [], [], []
    for strategy in strategies(source, position, len(deck.slides)):
        try:
            candidate, plan = prepare(source, strategy, position, len(deck.slides), policy, previous)
            plan['original_media_area']=baseline_media_area
            plan['narrative_role']='cover' if position==0 else 'closing' if position==len(deck.slides)-1 else 'content'
            if image_loader and strategy != 'original':
                from app.alpha_geometry import fit_visible
                for image in [e for e in candidate.elements if e.kind == 'image']:
                    if image.object_fit == 'contain' and image.focal_x == image.focal_y == 50:
                        fit_visible(image, image_loader)
            candidate = Slide.model_validate(candidate.model_dump(mode='json'))
            candidates.append(candidate)
            plans.append(plan)
            reports.append({'strategy': strategy, 'valid': False, 'critical': ['not_measured'], 'spec': candidate.composition.model_dump(mode='json') if candidate.composition else None})
        except ValueError as error:
            failures.append({'strategy': strategy, 'valid': False, 'critical': ['geometry_validation'], 'error': str(error)[:500]})
    summary = {'version': VERSION, 'input_sha256': input_hash(source, policy), 'slide_id': str(source.id),
        'slide_position': position + 1, 'model_calls': 0, 'gpu_calls': 0}
    valid = []
    if candidates:
        from app.renderers.engine import typography_candidates
        def guarded_adapt(candidate, plan, probes, rules):
            return preserve_user_objects(source, adapt(candidate, plan, probes, rules))
        optimized, measurements, probes, instrumentation = typography_candidates(deck, candidates, plans, policy, guarded_adapt, image_loader, font_loader)
        measured_reports = []
        for candidate, rows, plan, original_report in zip(optimized, measurements, plans, reports):
            try:
                candidate = Slide.model_validate(candidate.model_dump(mode='json'))
                from app.schemas import ArtisticCompositionSpec
                preferred = source.composition or candidate.composition or ArtisticCompositionSpec()
                # Gates need a spatial contract; the native original must not be
                # rewritten merely to supply that temporary assessment context.
                checked = candidate if candidate.composition else candidate.model_copy(update={'composition': preferred})
                gate = hard_assess(deck, source, checked, _profile(deck), rows, preferred, policy, image_loader)
                quality = quality_assess(candidate, rows, plan, gate, previous)
                original_report.update(valid=not gate['critical'], critical=gate['critical'], warnings=gate['warnings'],
                    spec=candidate.composition.model_dump(mode='json') if candidate.composition else None, quality=quality, score=quality['score'],
                    hard_checks={'occupancy': gate['occupancy'], 'minimum_body_font': gate['minimum_body_font']})
                if original_report['valid']: valid.append((quality['score'], len(valid), candidate, original_report))
                measured_reports.append(original_report)
            except ValueError as error:
                original_report.update(valid=False, critical=['geometry_validation'], error=str(error)[:500])
                measured_reports.append(original_report)
        reports = measured_reports + failures
        if capture: capture(optimized, reports, measurements)
        summary.update(instrumentation, browser_passes=instrumentation['measurement_rounds'])
    else:
        summary.update(browser_sessions=0, browser_passes=0, measurement_rounds=0, font_probes=0)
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
    elif original and selected_report['score'] < original[3]['score'] + ORIGINAL_MARGIN:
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
    summary['original_comparison']={'margin':ORIGINAL_MARGIN,'original_score':original[0] if original else None,'best_valid_score':max(v[0] for v in valid)}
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
    result.generation['experimental_design_version'] = VERSION
    return result, {'version': VERSION, 'slides': reports, 'candidate_count': sum(r['candidate_count'] for r in reports),
        'fallbacks': [r['slide_position'] for r in reports if r['fallback']],
        'seconds': round(time.perf_counter() - started, 4), 'cpu_seconds': round(time.process_time() - cpu, 4),
        'model_calls': 0, 'gpu_calls': 0,
        'limitations': ['Scores are explainable heuristics, not a substitute for individual and whole-deck visual review.']}
