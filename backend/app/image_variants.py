"""Sequential, independently checkpointed image choices under one GPU lease."""
from __future__ import annotations

import asyncio
import hashlib
import logging
import secrets
import time
from io import BytesIO
from uuid import UUID, uuid4

from PIL import Image, ImageDraw

from app.assets import AssetError, AssetStore, normalize_image
from app.db import ImageTask, now
from app.image_schemas import ImageParameters
from app.image_workflows import budget, graph
from app.providers.comfyui import ComfyError, ComfyExecutionError
from app.schemas import AITrace, ImageGeneration

log=logging.getLogger(__name__)
SEED_MODULUS=9007199254740992


def choices(result):
    if not result:return []
    return result.get('variants') or [{'index':1,'asset':result['asset'],'patch':result['patch']}]


def progress(index,count,fraction):
    return min(90,5+int((index+fraction)*85/count))


async def execute(jobs,task_id):
    row=jobs.get(task_id);artifacts=dict(row.artifacts)
    execution_started=time.perf_counter()
    try:
        p=ImageParameters.model_validate(artifacts.get('parameters') or row.input['parameters'])
        effective_prompt=p.prompt;palette_hash=None
        if row.input.get('palette_version')==1 and row.input.get('design_profile'):
            from app.design_system import DesignProfile,contextual_prompt,profile_hash
            design_profile=DesignProfile.model_validate(row.input['design_profile'])
            effective_prompt=contextual_prompt(p.prompt,design_profile);palette_hash=profile_hash(design_profile)
        effective_negative=p.negative_prompt
        if row.input.get('art_direction_profile'):
            from app.art_contracts import ArtDirectionProfile
            from app.art_direction import image_hint,digest
            art=ArtDirectionProfile.model_validate(row.input['art_direction_profile']);composition=row.input.get('art_image_composition',{})
            effective_prompt+='\n\n'+image_hint(art,composition.get('placement','balanced'),composition.get('ratio','auto'))
            artifacts['art_direction_sha256']=digest(art)
            artifacts['negative_prompt_guidance']='No unrelated technology motifs, inconsistent lighting, lettering, logos or decorative frames.'
            effective_negative=(p.negative_prompt+', ' if p.negative_prompt else '')+artifacts['negative_prompt_guidance']
            if len(effective_negative)>1500:raise ValueError('Effective negative prompt exceeds 1500 characters; canonical prompt is preserved')
        if row.input.get('imagery_style'):
            effective_prompt+='\n\n'+row.input['imagery_style']['generation_guidance']+' '+row.input.get('composition_guidance','')
        if len(effective_prompt)>3000:raise ValueError('Effective art-directed prompt exceeds 3000 characters; canonical prompt is preserved')
        count=p.variant_count
        jobs.update(task_id,status='running',stage='waiting_for_gpu',error=None)
        async with asyncio.timeout(min(3600,jobs.settings.image_timeout*count)):
            async with jobs.pipeline.resources.lease(jobs.provider,task_id):
                row=jobs.get(task_id);completed=choices(row.result)
                base_seed=artifacts.get('seed',p.seed if p.seed is not None else secrets.randbelow(SEED_MODULUS))
                artifacts.update(seed=base_seed,parameters=p.model_dump(mode='json'))
                source=None;content=None
                if len(completed)<count:
                    if p.source_asset_id:
                        content,source=AssetStore(jobs.store).get(row.project_id,str(p.source_asset_id))
                        artifacts['source_sha256']=hashlib.sha256(content).hexdigest()
                    if jobs.provider.name!='mock':
                        if row.input.get('parent_run_id'):artifacts['ram_preflight']=jobs.pipeline.resources.preflight()
                        caps=await jobs.provider.discover()
                        if not caps['connected']:raise ComfyError(caps['error'])
                        if not caps['workflows']:raise ComfyError(caps['error'] or 'Совместимые графы ComfyUI недоступны')
                        if p.checkpoint not in caps['checkpoints']:raise ComfyError('Выбранная модель .safetensors не установлена в ComfyUI')
                        if caps['missing_nodes']:raise ComfyError('В ComfyUI отсутствуют обязательные встроенные узлы')
                for index in range(len(completed),count):
                    seed=(base_seed+index)%SEED_MODULUS
                    if artifacts.get('active_variant',index+1)!=index+1:
                        artifacts.update(prompt_id=None,workflow=None)
                    artifacts['active_variant']=index+1
                    jobs.update(task_id,stage='prepare',progress=progress(index,count,0),artifacts=dict(artifacts))
                    if jobs.provider.name=='mock':
                        await asyncio.sleep(.2)
                        palette=('#e2e8f0','#e4eedc','#f2e0cc','#deddf2')
                        image=Image.new('RGB',(p.width,p.height),palette[index%4]);draw=ImageDraw.Draw(image)
                        draw.rectangle((30,30,p.width-30,p.height-30),outline='#486057',width=8)
                        draw.text((50,50),'MOCK IMAGE - NO MODEL INFERENCE',fill='#172e2a',font_size=20)
                        draw.text((50,90),f'Variant {index+1}/{count} / seed {seed}',fill='#172e2a',font_size=18)
                        stream=BytesIO();image.save(stream,format='PNG');output,mime=stream.getvalue(),'image/png'
                    else:
                        artifacts['budget']=budget(await jobs.provider.stats(),p)
                        for attempt in range(2):
                            if not artifacts.get('prompt_id'):artifacts.update(prompt_id=str(uuid4()),workflow=None)
                            prompt_id=artifacts['prompt_id'];artifacts['remote_unconfirmed']=True
                            jobs.update(task_id,artifacts=dict(artifacts))
                            state,_=await jobs.provider.state(prompt_id)
                            if state=='absent':
                                uploaded=artifacts.get('uploaded')
                                if source and not uploaded:
                                    uploaded=await jobs.provider.upload(task_id,content,source.media_type);artifacts['uploaded']=uploaded
                                workflow=graph(p.model_copy(update={'prompt':effective_prompt,'negative_prompt':effective_negative}),seed,f'{task_id}-v{index+1}',uploaded)
                                artifacts['workflow']=workflow
                                jobs.update(task_id,artifacts=dict(artifacts),attempts=jobs.get(task_id).attempts+1)
                                await jobs.provider.submit(prompt_id,task_id,workflow)
                                artifacts.setdefault('submissions',[]).append(dict(prompt_id=prompt_id,seed=seed,width=p.width,height=p.height,steps=p.steps))
                            jobs.update(task_id,stage='sampling',progress=progress(index,count,.15))
                            try:
                                def report(value):
                                    value=progress(index,count,value/100)
                                    if value>jobs.get(task_id).progress:jobs.update(task_id,progress=value)
                                async with asyncio.timeout(jobs.settings.image_timeout):
                                    history=await jobs.provider.wait(task_id,prompt_id,report)
                                artifacts.setdefault('histories',[]).append(dict(prompt_id=prompt_id,status=history.get('status'),observed_at=now()))
                                break
                            except ComfyError as error:
                                if str(error)!='GPU_OUT_OF_MEMORY' or not p.allow_oom_retry or attempt or artifacts.get('oom_retry'):raise
                                width=max(256,p.width//128*64);height=max(256,p.height//128*64)
                                if (width,height)==(p.width,p.height):raise
                                p=ImageParameters.model_validate({**p.model_dump(),'width':width,'height':height})
                                artifacts.update(oom_retry=True,prompt_id=None,parameters=p.model_dump(mode='json'))
                                jobs.update(task_id,stage='oom_retry',artifacts=dict(artifacts))
                        jobs.update(task_id,stage='download',progress=progress(index,count,.95))
                        output,mime=await jobs.provider.output(history)
                    normalized=await asyncio.to_thread(normalize_image,output,mime)
                    if normalized[2:]!=(p.width,p.height):raise AssetError('Размер результата ComfyUI отличается от утверждённых параметров задачи')
                    trace=ImageGeneration(provider=jobs.provider.name,job_id=UUID(task_id),workflow=p.mode+'.v1',checkpoint=p.checkpoint,family=p.family,prompt=p.prompt,negative_prompt=p.negative_prompt,seed=seed,width=p.width,height=p.height,steps=p.steps,cfg=p.cfg,sampler=p.sampler,scheduler=p.scheduler,denoise=1 if p.mode=='txt2img' else p.denoise,profile=p.profile,source_asset_id=p.source_asset_id,source_sha256=artifacts.get('source_sha256'),variant_index=index+1,variant_count=count)
                    if row.input.get('palette_version')==1:trace.effective_prompt=effective_prompt;trace.palette_profile_sha256=palette_hash
                    if row.input.get('art_direction_profile'):trace.art_direction_sha256=artifacts['art_direction_sha256'];trace.effective_negative_prompt=effective_negative
                    artifacts.update(prompt_id=None,workflow=None,remote_unconfirmed=False,active_variant=index+2)
                    with jobs.store.session.begin() as session:
                        task=session.get(ImageTask,task_id)
                        asset=AssetStore(jobs.store).create(session,row.project_id,f'{jobs.provider.name}-{task_id}-v{index+1}.png',normalized)
                        candidate={'index':index+1,'asset':asset,'patch':{'asset_id':asset['id'],'image_prompt':p.prompt,'image_generation':trace.model_dump(mode='json'),'ai':AITrace(provider=jobs.provider.name,model=p.checkpoint,instruction=p.prompt,created_at=now()).model_dump(mode='json')}}
                        completed=[*choices(task.result),candidate]
                        task.result={'asset':completed[0]['asset'],'patch':completed[0]['patch'],'slide_id':row.input['slide_id'],'element_id':row.input['element']['id'],'baseline_element':row.input.get('baseline_element',row.input['element']),'mock':jobs.provider.name=='mock','variants':completed}
                        task.artifacts=dict(artifacts);task.progress=progress(index+1,count,0);task.sequence+=1;task.updated_at=now()
                    jobs.mirror(task_id)
                jobs.update(task_id,stage='memory_release',progress=95)
            artifacts.update(release=getattr(jobs.provider,'release_report',None),remote_unconfirmed=False,execution_seconds=round(time.perf_counter()-execution_started,3))
            jobs.update(task_id,status='completed',stage='completed',progress=100,artifacts=dict(artifacts))
    except asyncio.CancelledError:
        artifacts['execution_seconds']=round(time.perf_counter()-execution_started,3)
        if not jobs.closing and jobs.provider.name=='comfyui' and artifacts.get('prompt_id'):
            try:await asyncio.wait_for(jobs.provider.cancel(artifacts['prompt_id']),10)
            except Exception:log.warning('Could not confirm targeted image cancellation task=%s',task_id)
        confirmed=await jobs.remote_stopped(artifacts.get('prompt_id')) if jobs.provider.name=='comfyui' and not jobs.closing else False
        artifacts['remote_unconfirmed']=bool(jobs.provider.name=='comfyui' and artifacts.get('prompt_id') and not confirmed)
        jobs.update(task_id,status='interrupted' if jobs.closing else 'cancelled',artifacts=dict(artifacts),error='Application stopped. Resume the image checkpoint.' if jobs.closing else None)
        if confirmed and jobs.provider.name=='comfyui':
            try:
                # The original lease exits before this cancellation handler.
                # Release owned caches only after targeted remote stop is known.
                async with jobs.pipeline.resources.lease(jobs.provider,task_id):pass
            except Exception:log.warning('Post-parent-cancellation memory release unverified task=%s',task_id)
    except Exception as error:
        artifacts['execution_seconds']=round(time.perf_counter()-execution_started,3)
        log.exception('image_task_failed task=%s',task_id)
        message=str(error)[:500] if isinstance(error,(AssetError,ComfyError,ValueError)) else 'Не удалось завершить генерацию. Проверьте локальный ComfyUI и возобновите задачу'
        if isinstance(error,TimeoutError):message='Истёк лимит времени. Возобновление проверит сохранённую задачу на сервере'
        artifacts['remote_unconfirmed']=bool(jobs.provider.name=='comfyui' and artifacts.get('prompt_id') and not isinstance(error,ComfyExecutionError))
        jobs.update(task_id,status='interrupted' if isinstance(error,TimeoutError) else 'failed',artifacts=dict(artifacts),error=message)
