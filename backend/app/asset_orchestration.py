"""Checkpointed resource execution through existing ImageJobs; no scheduler."""
from __future__ import annotations
import asyncio,hashlib,json,re
from uuid import UUID
from collections import Counter
from app.asset_contracts import AssetPlan,AssetResource,parse_plan
from app.schemas import Presentation,Element,ArtisticCompositionSpec
from app.image_schemas import ImageParameters
from app.image_variants import choices
from app.design_system import policy_at

def sha(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def performance(pipeline,run_id):
    from sqlalchemy import select
    from app.db import ImageTask,Run
    with pipeline.store.session() as session:
        jobs=list(session.scalars(select(ImageTask).where(ImageTask.input['parent_run_id'].as_string()==run_id)))
        previous=session.get(Run,run_id).artifacts.get('asset_performance',{}).get('leases',[])
    owners={run_id,*[j.id for j in jobs]}
    leases={v['lease_id']:v for v in [*previous,*pipeline.resources.observations] if v['owner_job'] in owners}
    return dict(image_jobs=len(jobs),jobs=[dict(id=j.id,status=j.status,attempts=j.attempts,execution_seconds=j.artifacts.get('execution_seconds'),
        submissions=j.artifacts.get('submissions',[]),histories=j.artifacts.get('histories',[]),budget=j.artifacts.get('budget'),release=j.artifacts.get('release'),
        ram_preflight=j.artifacts.get('ram_preflight'),provider_contract=j.input.get('provider_contract'),group_release=j.artifacts.get('group_release'),prompt_compilation=j.artifacts.get('prompt_compilation')) for j in jobs],leases=list(leases.values()),
        gpu_peak_bytes=None,comfy_model_load_count=None,comfy_load_note='ComfyUI history/cache events retained; exact diffusion model load count and peak driver memory unavailable.')

def build(deck,outline,brief,artifacts,image_provider):
    design=artifacts['design_profile'];art=artifacts['art_direction_profile']
    imagery=dict(version='1.0',medium=art['imagery_medium'],lighting=art['imagery_lighting'],saturation=art['imagery_saturation'],
        palette=design['colors'],art_direction_reference=sha(art),identity_consistency=False,
        generation_guidance='One coherent imagery series: '+art['image_consistency']+'. Preserve natural material colors within the supplied palette. Clear intentional subject silhouette and uncluttered negative space. Text-free single scene, not a webpage or collage. Papers are blank, books closed, screens turned away. No writing, logos, captions, UI labels or painted frame. Independent images do not promise character identity.')
    source_hash=sha(dict(outline=outline.model_dump(mode='json'),plan=artifacts['deck_visual'],settings=brief.asset_settings.model_dump(mode='json'),imagery=imagery))
    resources=[]
    for i,slide in enumerate(deck.slides):
        intent=artifacts['deck_visual']['slides'][i];base=intent['resource'];scene=artifacts['visual'][i]
        images=[e for e in slide.elements if e.kind=='image']
        if not images:
            icons=[e for e in slide.elements if e.kind=='icon' and not e.icon_id.startswith('step-')]
            metric=any(e.kind=='text' and e.text_style and e.text_style.role=='metric' for e in slide.elements)
            category='native_diagram' if slide.semantic_kind=='process' else 'numeric_metric' if metric else 'semantic_icon' if icons else 'none' if base['kind']=='none' else 'typography_only'
            resources.append(AssetResource(**{**base,'version':'1.1'},resource_id=f's{i+1}-native',slide_position=i+1,slide_id=slide.id,
                category=category,provider='native',status='ready',source_hash=source_hash,art_direction_reference=sha(art),
                reason=scene['reason']+(' Native numeric emphasis only; no approved typed chart series exists.' if base['kind']=='data_visualization' else '')[:600],
                provenance=dict(planned_kind=base['kind'],actual_semantic_kind=scene['kind'],icon_ids=[e.icon_id for e in icons],optional_raster_declined=base['kind'] in ('hero_image','supporting_image'))))
            continue
        for n,e in enumerate(images):
            protected_block=any(str(e.id)==v['id'] for v in artifacts.get('director_protected_media',{}).get(str(i+1),[]))
            # A protected empty frame is not a completed raster. Preserve its
            # ID/prompt/effects, but finish it when new generation is permitted.
            existing=bool(e.asset_id)
            manual=brief.asset_settings.mode=='manual' or protected_block and policy_at(brief,i+1)=='off'
            role='full_bleed' if slide.composition.layout_family.startswith('full-bleed') else 'hero' if intent['narrative_role'] in ('cover','section_opener') or base['kind']=='hero_image' else 'conceptual_visual' if scene.get('media_kind')=='illustration' else 'supporting'
            ratio=e.width/e.height;w,h=min([(768,448),(640,512),(576,576),(512,640),(448,768)],key=lambda p:abs(__import__('math').log(ratio/(p[0]/p[1]))))
            category='hero_illustration' if role in ('hero','full_bleed') else 'realistic_photograph' if scene.get('media_kind')=='photo' else 'conceptual_illustration' if scene.get('media_kind')=='illustration' else 'supporting_illustration'
            placement=slide.composition.media_placement
            guidance=f'{role} image; measured {placement} region {round(e.width)} by {round(e.height)}, output {w}:{h}. Keep the complete significant subject inside the central 70 percent; preserve breathing room around it. No critical details near crop edges.'
            ratio_name=min({'16:9':16/9,'4:3':4/3,'1:1':1,'3:4':3/4},key=lambda k:abs(__import__('math').log((w/h)/{'16:9':16/9,'4:3':4/3,'1:1':1,'3:4':3/4}[k])))
            resource_hash=sha(dict(source=source_hash,position=i+1,element=e.model_dump(mode='json'),role=role))
            resources.append(AssetResource(**{**base,'version':'1.1','aspect_ratio':ratio_name,'placement':placement},resource_id=f's{i+1}-image{n+1}',slide_position=i+1,slide_id=slide.id,element_id=e.id,
                category=category,media_role=role,provider='existing' if existing else image_provider,
                required=existing or policy_at(brief,i+1)=='required',subject=e.image_prompt,positive_prompt=e.image_prompt,
                composition_guidance=guidance,art_direction_reference=sha(art),source_hash=resource_hash,
                status='ready' if existing else 'manual' if manual else 'planned',
                width=w,height=h,slot_width=e.width,slot_height=e.height,reason=scene['reason'],
                provenance=dict(existing_asset_id=str(e.asset_id) if e.asset_id else None,protected=existing,protected_block=protected_block,planned_kind=base['kind'],requested_aspect_ratio=base['aspect_ratio'],requested_placement=base['placement'])))
    return AssetPlan(source_hash=source_hash,imagery_style=imagery,resources=resources)

async def execute(pipeline,run_id,deck,brief,artifacts,checkpoint):
    plan=parse_plan(artifacts['asset_plan']);jobs=pipeline.images
    def save():artifacts['asset_plan']=plan.model_dump(mode='json');checkpoint()
    if brief.asset_settings.mode!='manual':
        from sqlalchemy import select,func
        from app.db import ImageAsset
        with pipeline.store.session() as session:stored=session.scalar(select(func.count()).select_from(ImageAsset).where(ImageAsset.project_id==str(deck.project_id)))
        needed=sum((brief.asset_settings.variants if brief.asset_settings.mode=='assisted' else 1) for r in plan.resources if r.provider not in ('native','existing') and r.status=='planned' and not r.job_id)
        if stored+needed>128:raise ValueError('Planned variants exceed the existing 128-image project budget. Select fewer variants or automatic/manual mode; no new image jobs started.')
    async def execute_one(resource,save):
        task=jobs.get(str(resource.job_id))
        if task.status!='completed':
            if task.status not in ('running','queued'):jobs.prepare_owned_resume(task.id,run_id)
            resource.status='generating';save()
            await jobs.execute(task.id)
            task=jobs.get(task.id)
        if task.status in ('cancelled','interrupted'):
            resource.status=task.status;resource.reason=task.error or 'Generation interrupted; saved variants/remote prompt retained';save()
            if task.status=='cancelled' or pipeline.closing:raise asyncio.CancelledError()
            raise ValueError(resource.reason)
        if task.status!='completed':
            resource.status='failed';resource.reason=task.error or 'Image generation failed';save()
            # Never omit a possibly still running remote execution.
            if resource.required or task.artifacts.get('remote_unconfirmed'):raise ValueError(resource.reason)
            resource.status='omitted';resource.reason='Optional image omitted after failure: '+resource.reason;save();return
        if brief.asset_settings.mode=='assisted' and resource.selected_variant is None:
            resource.status='awaiting_selection';save()
        else:resource.selected_variant=resource.selected_variant or 1;resource.status='ready';save()
    if plan.version=='2.0':
        from app.asset_engine_v2 import execute as execute_v2
        return await execute_v2(pipeline,run_id,deck,brief,artifacts,checkpoint,execute_one)
    for resource in plan.resources:
        if resource.provider in ('native','existing') or resource.status in ('ready','omitted','manual'):continue
        if resource.provider!=jobs.provider.name:raise ValueError('Restore the original image provider before resuming the frozen visual asset plan')
        p=ImageParameters(checkpoint=brief.asset_settings.checkpoint,prompt=resource.positive_prompt,negative_prompt=resource.negative_prompt,
            width=resource.width,height=resource.height,steps=brief.asset_settings.steps,profile=brief.asset_settings.profile,
            variant_count=brief.asset_settings.variants if brief.asset_settings.mode=='assisted' else 1)
        if not resource.job_id:
            resource.job_id=UUID(jobs.for_run(run_id,resource,p,deck,artifacts['design_profile'],artifacts['art_slide_profiles'][resource.slide_position-1],plan.imagery_style));save()
        await execute_one(resource,save)
    pending=any(r.status=='awaiting_selection' for r in plan.resources)
    return not pending

def apply_results(pipeline,deck,plan):
    deck=deck.model_copy(deep=True)
    for r in plan.resources:
        if r.provider=='native' or not r.element_id:continue
        slide=next(s for s in deck.slides if s.id==r.slide_id)
        if r.provider=='existing':
            from app.assets import AssetStore
            target=next(e for e in slide.elements if e.id==r.element_id)
            _,asset=AssetStore(pipeline.store).get(str(deck.project_id),str(target.asset_id))
            r.provenance.update(asset_id=str(target.asset_id),sha256=asset.sha256,reuse_reason='Protected existing pixels retained verbatim; new imagery style is not forced onto user assets')
            continue
        if r.status=='omitted':
            slide.elements=[e for e in slide.elements if e.id!=r.element_id];continue
        if r.status=='manual':continue
        if r.status!='ready' or not r.job_id or r.selected_variant is None:raise ValueError('Selected visual resource is incomplete')
        job=pipeline.images.get(str(r.job_id));options=choices(job.result)
        option=next((v for v in options if v['index']==r.selected_variant),None)
        if not option:raise ValueError('Chosen variant is unavailable')
        target=next(e for e in slide.elements if e.id==r.element_id)
        changed=Element.model_validate({**target.model_dump(mode='json'),**option['patch']})
        # Contain preserves the entire generated subject. Protected user choices
        # are untouched. Manual cover/focal point remain editable in the editor.
        changed.object_fit='contain'
        slide.elements=[changed if e.id==target.id else e for e in slide.elements]
        from app.assets import AssetStore
        _,asset=AssetStore(pipeline.store).get(str(deck.project_id),option['asset']['id'])
        r.provenance.update(asset_id=option['asset']['id'],sha256=asset.sha256,generation=option['patch']['image_generation'],reuse_reason='persisted selected resource; not regenerated on resume')
    from app.assets import AssetStore
    with pipeline.store.session() as session:AssetStore(pipeline.store).validate_references(session,deck)
    deck.generation.update(visual_assets_version=plan.version,asset_plan=plan.model_dump_json(),imagery_style=json.dumps(plan.imagery_style),asset_plan_sha256=sha(plan.model_dump(mode='json')))
    deck.generation['asset_completion']='manual_pending' if any(r.status=='manual' for r in plan.resources) else 'complete'
    return deck

async def compose(pipeline,deck,brief,artifacts,checkpoint):
    from app.art_engine import choose
    from app.assets import AssetStore
    from app.fonts import FontStore
    from app.schemas import Slide
    from app.design_system import DesignProfile
    from app.deck_quality import report
    plan=parse_plan(artifacts['asset_plan']);deck=apply_results(pipeline,deck,plan)
    saved=artifacts.setdefault('media_layout_partial',[]);reports=[]
    input_hash=sha(deck.model_dump(mode='json'))
    for i,slide in enumerate(deck.slides):
        if i<len(saved):
            if saved[i]['source_hash']!=input_hash:raise ValueError('Final media composition checkpoint changed')
            deck.slides[i]=Slide.model_validate(saved[i]['slide']);reports.append(saved[i]['report']);continue
        spec=ArtisticCompositionSpec.model_validate(artifacts['composition'][i])
        if not any(e.kind=='image' for e in slide.elements):
            spec.media_placement='none'
            if spec.layout_family in ('media-left','media-right','media-bottom','full-bleed-left','full-bleed-right','asymmetric-split'):spec.layout_family='text-only'
        result,r=await asyncio.to_thread(choose,deck,slide,spec,DesignProfile.model_validate(artifacts['design_profile']),AssetStore(pipeline.store).loader(str(deck.project_id)),FontStore(pipeline.store).loader(str(deck.project_id)))
        deck.slides[i]=result;reports.append(r)
        saved.append(dict(source_hash=input_hash,slide=result.model_dump(mode='json'),report=r));checkpoint()
    artifacts['composition_report']=reports;artifacts['deck_quality_report']=report(deck,reports)
    artifacts['asset_plan']=plan.model_dump(mode='json')
    actual=[r for r in plan.resources if r.provenance.get('sha256')]
    artifacts['asset_quality_report']=dict(version='1.0',facts=dict(resources=len(plan.resources),categories=dict(Counter(r.category for r in plan.resources)),
        completed=sum(r.status=='ready' for r in plan.resources),omitted=sum(r.status=='omitted' for r in plan.resources),
        manual_pending=sum(r.status=='manual' for r in plan.resources),
        unique_generated_hashes=len({r.provenance['sha256'] for r in actual if r.provider!='existing'})),
        imagery_style=plan.imagery_style,semantic_extraction_warnings=artifacts.get('asset_assignment_warnings',[]),reuse=[dict(resource_id=r.resource_id,sha256=r.provenance['sha256'],reason=r.provenance['reuse_reason']) for r in actual],
        limitations=['Style snapshot agreement is a recorded fact, pixel/semantic consistency requires visual review.','No automatic vision repair or character identity guarantee.'])
    return deck
