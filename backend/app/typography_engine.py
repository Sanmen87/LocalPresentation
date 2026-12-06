"""Opt-in composition 2.1: programmatic typography, no extra inference calls."""
from __future__ import annotations
import hashlib,json,time
from app.composition import candidate_specs,input_hash
from app.composition_qa import assess
from app.typography_layout import prepare,adapt
from app.typography_scoring import score
from app.schemas import Slide
from app.preservation import restore


def checkpoint_hash(slide,spec,profile,policy):
    return hashlib.sha256((input_hash(slide,spec,profile)+policy.model_dump_json()).encode()).hexdigest()


def choose(deck,slide,spec,profile,image_loader=None,font_loader=None,policy=None,capture=None,extension=None):
    from app.typography_policy import policy as make_policy
    from app.typography_contracts import TypographyPolicy
    from app.renderers.engine import typography_candidates
    if policy is None:policy=TypographyPolicy.model_validate_json(deck.generation['typography_policy']) if deck.generation.get('typography_policy') else make_policy()
    start=time.perf_counter();cpu=time.process_time();candidates=[];plans=[];reports=[]
    for proposed in (extension.candidates(slide,spec) if extension else candidate_specs(slide,spec)):
        try:
            candidate,plan=(extension.prepare if extension else prepare)(slide,proposed,profile,policy);candidates.append(restore(slide,candidate));plans.append(plan)
        except ValueError as error:reports.append(dict(valid=False,score=0,critical=['geometry_validation'],error=str(error)[:500],spec=proposed.model_dump(mode='json')))
    summary=dict(version='2.1',typography_version='2.0',layout_revision='measured-timeline-rows.v1',input_sha256=checkpoint_hash(slide,spec,profile,policy),candidates=reports)
    if candidates:
        adapt_candidate=extension.adapt if extension else adapt
        candidates,measurements,probes,instrumentation=typography_candidates(deck,candidates,plans,policy,lambda s,p,m,r:restore(slide,adapt_candidate(s,p,m,r)),image_loader,font_loader)
        valid=[]
        for candidate,measured,layout_plan in zip(candidates,measurements,plans):
            try:candidate=Slide.model_validate(candidate.model_dump(mode='json'))
            except ValueError as error:
                reports.append(dict(valid=False,score=0,critical=['geometry_validation'],error=str(error)[:500],spec=candidate.composition.model_dump(mode='json')))
                continue
            gate=assess(deck,slide,candidate,profile,measured,spec,policy,image_loader);quality=score(candidate,measured,policy,deck,preferred_family=spec.layout_family)
            if layout_plan.get('alpha_media_layout'):gate['alpha_media_layout']=layout_plan['alpha_media_layout']
            gate.update(spec=candidate.composition.model_dump(mode='json'),typography=quality,score=quality['score']);gate['critical']+=quality['critical'];gate['valid']=not gate['critical'];reports.append(gate)
            if extension:
                gate['art_direction']=extension.score(candidate);gate['score']=round(.8*quality['score']+.2*gate['art_direction']['score'],3)
                if hasattr(extension,'rank'):extension.rank(candidate,gate,measured)
            if gate['valid']:valid.append((gate['score'],len(valid),candidate,gate))
        if capture:capture(candidates,reports,measurements)
        summary.update(**instrumentation,browser_passes=instrumentation['measurement_rounds'])
    else:valid=[];summary.update(browser_sessions=0,browser_passes=0,measurement_rounds=0,font_probes=0)
    summary.update(candidate_count=len(reports),seconds=round(time.perf_counter()-start,4),cpu_seconds=round(time.process_time()-cpu,4))
    if not valid:
        error=ValueError('No valid adaptive typography candidate; approved text, groups and saved presentation are preserved. Review density/media or font diagnostics.');error.report=summary;raise error
    _,_,selected,report=max(valid,key=lambda r:(r[0],-r[1]));summary.update(selected=selected.composition.model_dump(mode='json'),score=report['score'],typography_decisions=report['typography']['decisions'])
    return Slide.model_validate(selected.model_dump(mode='json')),summary
