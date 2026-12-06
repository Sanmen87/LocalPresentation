"""Opt-in measured editorial composition without LLM, GPU or raster-only output."""
from __future__ import annotations
import hashlib
import json
import time
from app.composition_qa import assess as hard_assess
from app.experimental_layout import VERSION, prepare, strategies, adapt
from app.experimental_quality import assess as quality_assess, pareto_flags
from app.schemas import Presentation, Slide
from app.typography_contracts import TypographyPolicy
from app.typography_policy import policy as default_policy


def input_hash(slide, policy):
    payload = {'version': VERSION, 'slide': slide.model_dump(mode='json'), 'typography_policy': policy.model_dump(mode='json')}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def choose_slide(deck, source, position, image_loader=None, font_loader=None, policy=None, previous=None, capture=None):
    policy = (policy or (TypographyPolicy.model_validate_json(deck.generation['typography_policy'])
        if deck.generation.get('typography_policy') else default_policy())).model_copy(deep=True)
    cta = policy.roles['call_to_action']
    cta.preferred = max(cta.preferred, 68)
    started = time.perf_counter()
    cpu = time.process_time()
    candidates, plans, reports, failures = [], [], [], []
    for strategy in strategies(source, position, len(deck.slides)):
        try:
            candidate, plan = prepare(source, strategy, position, len(deck.slides), policy, previous)
            if image_loader:
                from app.alpha_geometry import fit_visible
                for image in [e for e in candidate.elements if e.kind == 'image']:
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
        optimized, measurements, probes, instrumentation = typography_candidates(deck, candidates, plans, policy, adapt, image_loader, font_loader)
        measured_reports = []
        for candidate, rows, plan, original_report in zip(optimized, measurements, plans, reports):
            try:
                candidate = Slide.model_validate(candidate.model_dump(mode='json'))
                preferred = source.composition or candidate.composition
                gate = hard_assess(deck, source, candidate, _profile(deck), rows, preferred, policy, image_loader)
                quality = quality_assess(candidate, rows, plan, gate, previous)
                original_report.update(valid=not gate['critical'], critical=gate['critical'], warnings=gate['warnings'],
                    spec=candidate.composition.model_dump(mode='json'), quality=quality, score=quality['score'],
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
    elif original and selected_report['score'] < original[3]['score'] + 1.5:
        _, _, selected, selected_report = original
        selection_reason = 'original_preserved_without_meaningful_score_improvement'
    alternatives = []
    for score, _, candidate, report in sorted(valid, key=lambda item: item[0], reverse=True):
        if not alternatives or report['strategy'] == 'original' or report.get('pareto'):
            alternatives.append({'strategy': report['strategy'], 'score': score, 'quality': report['quality'],
                'slide': candidate.model_dump(mode='json')})
        if len(alternatives) == 3: break
    summary.update(fallback=False, selected_strategy=selected_report['strategy'], selected=selected.composition.model_dump(mode='json') if selected.composition else None,
        score=selected_report['score'], quality=selected_report['quality'], selection_reason=selection_reason,
        source_intent=selected_report['quality']['intent'], alternatives=alternatives)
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
