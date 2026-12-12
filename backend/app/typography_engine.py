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


def choose(deck,slide,spec,profile,image_loader=None,font_loader=None,policy=None,capture=None,extension=None,*,measurement_session=None):
    if deck.canvas:
        from app.canvas import CanvasContext
        from app.page_composition import CanvasStrategy,page_policy
        from app.composition_context import build_context
        from app.measured_composition import compose
        policy=page_policy(CanvasContext.from_presentation(deck),policy.profile if policy else 'educational')
        context=build_context(deck,slide,preferred=spec,design=profile,policy=policy,image_loader=image_loader,font_loader=font_loader)
        return compose(context,CanvasStrategy(),capture=capture,session=measurement_session)
    from app.typography_policy import policy as make_policy
    from app.typography_contracts import TypographyPolicy
    from app.renderers.engine import typography_candidates
    if policy is None:policy=TypographyPolicy.model_validate_json(deck.generation['typography_policy']) if deck.generation.get('typography_policy') else make_policy()
    from app.composition_context import build_context
    from app.layout_strategies import ClassicStrategy
    from app.measured_composition import compose
    context=build_context(deck,slide,preferred=spec,design=profile,policy=policy,image_loader=image_loader,font_loader=font_loader)
    return compose(context,ClassicStrategy(extension),capture=capture,session=measurement_session)


def select_classic(context,strategy,batch,start,cpu,capture=None):
    from app.measured_composition import CORE_REVISION, measurement_facts
    deck,slide,spec,profile,policy=context.deck.copy(),context.source.copy(),context.preferred(),context.design.copy(),context.typography.copy()
    extension=strategy.extension
    reports=[dict(valid=False,score=0,critical=['geometry_validation'],error=error,spec=proposal.spec().model_dump(mode='json')) for proposal,error in batch.failures]
    summary=dict(version='2.1',typography_version='2.0',layout_revision='measured-timeline-rows.v1',input_sha256=checkpoint_hash(slide,spec,profile,policy),candidates=reports)
    valid=[]
    for item in batch.candidates:
        candidate,measured,layout_plan=item.slide,item.rows,item.plan
        if item.error:
            reports.append(dict(valid=False,score=0,critical=['geometry_validation'],error=item.error,spec=candidate.composition.model_dump(mode='json')))
            continue
        gate=item.gate;quality=score(candidate,measured,policy,deck,preferred_family=spec.layout_family)
        if layout_plan.get('alpha_media_layout'):gate['alpha_media_layout']=layout_plan['alpha_media_layout']
        gate.update(spec=candidate.composition.model_dump(mode='json'),typography=quality,score=quality['score']);gate['critical']+=quality['critical'];gate['valid']=not gate['critical'];reports.append(gate)
        if extension:
            gate['art_direction']=extension.score(candidate);gate['score']=round(.8*quality['score']+.2*gate['art_direction']['score'],3)
            if hasattr(extension,'rank'):extension.rank(candidate,gate,measured)
        if gate['valid']:valid.append((gate['score'],len(valid),candidate,gate))
    if capture and batch.optimized:capture(batch.optimized,reports,batch.measurements)
    summary.update(batch.instrumentation)
    summary['shared_core']={'version':CORE_REVISION,'context':strategy.diagnostics(context),
        'measurements':measurement_facts(batch)}
    summary.update(candidate_count=len(reports),seconds=round(time.perf_counter()-start,4),cpu_seconds=round(time.process_time()-cpu,4))
    if not valid:
        error=ValueError('No valid adaptive typography candidate; approved text, groups and saved presentation are preserved. Review density/media or font diagnostics.');error.report=summary;raise error
    _,_,selected,report=max(valid,key=lambda r:(r[0],-r[1]));summary.update(selected=selected.composition.model_dump(mode='json'),score=report['score'],typography_decisions=report['typography']['decisions'])
    return Slide.model_validate(selected.model_dump(mode='json')),summary
