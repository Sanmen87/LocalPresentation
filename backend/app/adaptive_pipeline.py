"""Opt-in design stage. Checkpoints own the selected spec, decisions and exact native pages."""
import asyncio
from functools import lru_cache
from pathlib import Path
from uuid import NAMESPACE_URL,uuid5

from app.adaptive import prepare,bind,page,finish
from app.adaptive_director import direct,authored
from app.composition_context import canonical,digest
from app.fonts import FontStore
from app.schemas import AppliedTemplate,Brief,Outline,Presentation,TemplateSpec
from app.typography_fonts import Registry


def implementation():
    root=Path(__file__).parent
    names=('adaptive','adaptive_contracts','adaptive_layout','adaptive_director','adaptive_pipeline',
           'creative_graphics','creative_toolkit','declarative_compiler','declarative_strategy','typography_fonts')
    return digest(b''.join((root/(name+'.py')).read_bytes() for name in names))


async def compose_professional(store,pid,brief,artifacts,resources,provider,run_id,stamp,timeout,checkpoint,progress):
    if artifacts['professional_version']!='professional.v1' or artifacts['professional_sha']!=implementation():
        raise ValueError('Restore the original professional implementation before resuming')
    spec=AppliedTemplate.model_validate(artifacts['template']).spec
    outline=Outline.model_validate(artifacts['outline'])
    state=artifacts.setdefault('professional_plan',{})
    automatic=brief.semantic_design and provider.name!='mock'
    if automatic and len(state.get('choices',[]))<len(outline.slides):
        async with resources.lease(provider,run_id):
            await direct(spec,brief,outline,provider,state,checkpoint,timeout)
    if automatic:
        choices=await direct(spec,brief,outline,provider,state,checkpoint,timeout)
    else:
        choices=authored(spec,brief,outline)
        state.update(choices=[d.model_dump() for d in choices],mode='authored')
    deck,spec,plans=prepare(pid,brief,outline,spec,choices,artifacts['content_provider'],artifacts['content_model'],stamp)
    if artifacts.get('plan'):
        plan=artifacts['plan']
        for slide,planned in zip(deck.slides,plan['slides'],strict=True):
            slide.source_chunk_ids=planned['source_ids']
        deck.generation.update(source_sha256=plan['source_sha256'],plan_version='1.0',
                               slide_count_mode=brief.slide_count_mode,plan_run_id=run_id)
    artifacts['professional_fonts']=bind(deck,spec,brief,Registry(store,pid),artifacts.get('professional_fonts'))
    fonts=FontStore(store).loader(pid)
    signature=digest(canonical([deck.model_dump(mode='json'),plans]))
    if artifacts.setdefault('professional_input',signature)!=signature:
        raise ValueError('Professional checkpoint inputs changed')
    partial=artifacts.setdefault('professional_partial',[])
    checkpoint()
    slides=[]
    reports=[]
    for i,d in enumerate(choices):
        if i<len(partial):
            entry=partial[i]
            if digest(canonical(entry['slide']))!=entry['sha']:
                raise ValueError('Damaged professional page')
            slide=Presentation.model_validate({**deck.model_dump(mode='json'),'slides':[entry['slide']]}).slides[0]
            if slide.id!=deck.slides[i].id:
                raise ValueError('Professional page order changed')
            report=entry['report']
        else:
            slide,report=await asyncio.to_thread(page,deck,spec,brief,outline,i,d,None,fonts)
            raw=slide.model_dump(mode='json')
            report={k:report[k] for k in ('actual','fallback','creative_draft_sha256')}
            partial.append(dict(slide=raw,sha=digest(canonical(raw)),report=report))
            progress(i+1,len(choices))
        slides.append(slide)
        reports.append(report)
    deck=finish(deck,slides,reports)
    artifacts['professional_pages']=[dict(**plan,**report) for plan,report in zip(plans,reports)]
    artifacts.pop('professional_partial',None)
    deck.generation.update(design_provider=provider.name if automatic else 'authored',
        design_run_id=run_id,content_run_id=str(artifacts['storyboard'].get('source_run_id') or ''),
        storyboard_sha256=digest(outline.model_dump_json()),style_tokens=spec.tokens.model_dump_json())
    return deck


@lru_cache(maxsize=24)
def preview(spec_json,brief_json,compact=False):
    from app.workflow_api import preview_outline
    spec=TemplateSpec.model_validate_json(spec_json)
    brief=Brief.model_validate_json(brief_json)
    outline=preview_outline()
    outline.slides=[outline.slides[i] for i in ((0,) if compact else (0,1,4))]
    brief.include_images=False
    choices=authored(spec,brief,outline)
    deck,spec,_=prepare(uuid5(NAMESPACE_URL,spec_json),brief,outline,spec,choices)
    fonts=bind(deck,spec,brief)
    rows=[page(deck,spec,brief,outline,i,d,fonts=fonts) for i,d in enumerate(choices)]
    deck=finish(deck,*zip(*rows))
    # Browser previews use installed family names. No synthetic project font URLs.
    for s in deck.slides:
        for e in s.elements:
            if e.kind=='text':
                e.font_asset_id=None
                t=spec.tokens.typography
                e.font_family=t.heading_font if e.text_style.role in ('cover_title','slide_title','card_title') else t.body_font
    return deck.model_dump(mode='json')
