"""SQLite-owned image jobs. Result assets are proposals until explicitly applied."""
from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from sqlalchemy import func, select

from app.assets import AssetError, AssetStore
from app.core import write_json
from app.db import ImageAsset, ImageTask, Project, image_task_data, now
from app.pipeline import Conflict
from app.providers.comfyui import ComfyUI

log = logging.getLogger(__name__)
ACTIVE = ('queued', 'running')


class MockImages:
    name = 'mock'
    unload_verified = True
    async def release(self): pass


class ImageJobs:
    def __init__(self, store, settings, pipeline):
        self.store, self.settings, self.pipeline = store, settings, pipeline
        self.provider = ComfyUI(settings, pipeline.resources) if settings.image_provider == 'comfyui' else MockImages()
        from app.image_providers import ImageProviderRegistry
        self.registry=ImageProviderRegistry(settings,pipeline.resources)
        self.tasks = {}
        self.closing = False
        self._group=None
        pipeline.images = self
        pipeline.resources.before_lease = self.guard

    async def guard(self, owner_job):
        with self.store.session() as session:
            rows = list(session.scalars(select(ImageTask).where(ImageTask.provider == 'comfyui', ImageTask.artifacts['remote_unconfirmed'].as_boolean() == True)))
        for row in rows:
            if row.id == owner_job: continue
            from app.image_schemas import parse_parameters
            remote=self.transport_for(parse_parameters(row.input['parameters']))
            try: state, _ = await remote.state(row.artifacts['prompt_id'])
            except Exception as error: raise ValueError('Не удалось проверить прежнюю задачу ComfyUI. Восстановите подключение и возобновите или остановите её перед использованием GPU') from error
            if state == 'running': raise ValueError('Предыдущая задача ComfyUI ещё использует GPU. Возобновите или остановите её в задачах изображений')
            self.update(row.id, artifacts={**row.artifacts, 'remote_unconfirmed': False})
        if self.settings.experimental_images:
            with self.store.session() as session:owner=session.get(ImageTask,str(owner_job)) if owner_job else None
            allowed=owner.artifacts.get('prompt_id') if owner else None
            from app.image_schemas import parse_parameters
            selected=self.transport_for(parse_parameters(owner.input['parameters'])) if owner else None
            if selected and self.pipeline.settings.provider=='lmstudio':
                import httpx
                key=self.settings.lmstudio_api_key.get_secret_value()
                async with httpx.AsyncClient(timeout=10,trust_env=False,headers={'Authorization':'Bearer '+key} if key else {}) as client:
                    response=await client.get(self.settings.lmstudio_url+'/api/v1/models');response.raise_for_status()
                    if any(m.get('loaded_instances') for m in response.json().get('models',[])):
                        raise ValueError('LM Studio still has a loaded model instance. Release it explicitly before image generation; user-owned instances were left untouched.')
            remotes=[self.provider,*[v for v in self.registry.transports.values() if v is not None]]
            for remote in dict.fromkeys(remotes):
                if remote.name=='mock':continue
                try:queue=await remote.json('GET','/queue')
                except Exception:continue
                if any(isinstance(v,list) and len(v)>1 and v[1]!=allowed for key in ('queue_running','queue_pending') for v in queue.get(key,[])):
                    raise ValueError('Another ComfyUI queue is using the shared GPU. Wait for it to finish; foreign work was not interrupted.')
                # Comfy servers have independent caches although the GPU is
                # shared. Only release verified app-owned idle OTHER servers.
                if remote is not selected:
                    stats=await remote.stats()
                    if any(d.get('torch_vram_total',0)>getattr(remote,'release_reserved_limit',0) for d in stats.get('devices',[])):
                        await remote.release()
                        if not remote.unload_verified:raise ValueError('Previous image server still holds GPU memory; owned unload could not be verified. No foreign work was interrupted.')

    def transport_for(self,parameters):return self.registry.transport(parameters,self.provider)

    @asynccontextmanager
    async def provider_group(self,run_id,task_ids):
        """Private sequential parent batch, sharing the existing physical lease."""
        from app.image_schemas import parse_parameters
        if not task_ids:yield;return
        provider=None
        for task_id in task_ids:
            row=self.get(task_id)
            if row.input.get('parent_run_id')!=run_id:raise Conflict('Provider groups require the same owned parent run')
            p=parse_parameters(row.input['parameters']);remote=self.transport_for(p)
            self.registry.validate(p,remote,row.input.get('provider_contract'))
            if provider is not None and provider is not remote:raise Conflict('A GPU group cannot switch provider transports')
            provider=remote
        async with self.pipeline.resources.lease(provider,task_ids[0]):
            if self._group is not None:raise Conflict('An image provider group is already active')
            self._group=(asyncio.current_task(),frozenset(task_ids),provider)
            try:yield
            finally:self._group=None

    @asynccontextmanager
    async def execution_lease(self,provider,task_id):
        group=self._group
        if group and group[0] is asyncio.current_task() and task_id in group[1] and provider is group[2]:
            await self.guard(task_id)
            yield
        else:
            async with self.pipeline.resources.lease(provider,task_id):yield

    async def status(self, refresh=False):
        if self.provider.name == 'mock':
            return {'provider': 'mock', 'mock': True, 'connected': True, 'checkpoints': ['MOCK.safetensors'], 'workflows': ['txt2img.v1', 'img2img.v1'], 'gpu': None, 'error': None}
        return await self.provider.discover(refresh)

    def get(self, task_id):
        with self.store.session() as session:
            task = session.get(ImageTask, str(task_id))
            if not task: raise KeyError('Image task not found')
            project = session.get(Project, task.project_id)
            if not project or project.deleted_at: raise KeyError('Project not found')
            return task

    def mirror(self, task_id):
        row = self.get(task_id)
        write_json(self.store.project_dir(row.project_id) / 'image-tasks' / f'{row.id}.json', {**image_task_data(row), 'input': row.input, 'artifacts': row.artifacts})

    def update(self, task_id, **changes):
        with self.store.session.begin() as session:
            row = session.get(ImageTask, task_id)
            for key, value in changes.items(): setattr(row, key, value)
            row.sequence += 1; row.updated_at = now()
        self.mirror(task_id)

    def start(self, project_id, request):
        transport=self.transport_for(request.parameters)
        try:self.registry.validate(request.parameters,transport)
        except ValueError as error:raise AssetError(str(error)) from error
        with self.store.session.begin() as session:
            project = session.get(Project, project_id)
            if not project or project.deleted_at: raise KeyError('Project not found')
            if project.revision != request.revision or self.pipeline.active_run(session, project_id): raise Conflict('Project changed or generation is active. Reload before generating')
            if not project.presentation or not any(s['id'] == str(request.slide_id) for s in project.presentation['slides']): raise AssetError('Слайд не найден в проекте')
            # Unsaved image blocks are allowed, but ownership of every referenced raster is checked.
            for asset_id in (request.element.asset_id, request.parameters.source_asset_id):
                if asset_id: AssetStore(self.store).get(project_id, str(asset_id))
            count=session.scalar(select(func.count()).select_from(ImageAsset).where(ImageAsset.project_id==project_id))
            if count+request.parameters.variant_count>128:raise AssetError('Недостаточно места для всех вариантов: лимит проекта — 128 изображений')
            payload={**request.model_dump(mode='json',exclude={'presentation'}),'baseline_element':request.element.model_dump(mode='json',exclude_unset=True)}
            from app.design_system import profile_from_deck
            from app.schemas import Presentation
            payload['palette_version']=1
            if getattr(request.parameters,'prompt_policy','legacy')=='v1':
                payload.update(prompt_compiler_version='1.0',provider_contract=self.registry.contract(request.parameters,transport))
            source=request.presentation or Presentation.model_validate(project.presentation)
            if str(source.project_id)!=project_id:raise AssetError('Presentation belongs to another project')
            if not any(s.id==request.slide_id for s in source.slides):raise AssetError('Slide is absent')
            AssetStore(self.store).validate_references(session,source)
            from app.fonts import FontStore
            FontStore(self.store).validate_references(session,source)
            if request.parameters.palette_mode=='template':
                design_profile=profile_from_deck(source)
                selected=next(s for s in source.slides if s.id==request.slide_id)
                if selected.background:design_profile.colors.background=selected.background
                payload['design_profile']=design_profile.model_dump(mode='json')
                if source.generation.get('art_direction_profile'):
                    import json
                    from app.art_contracts import ArtDirectionProfile
                    frozen=json.loads(source.generation.get('art_slide_profiles','{}')).get(str(selected.id))
                    payload['art_direction_profile']=ArtDirectionProfile.model_validate(frozen).model_dump(mode='json') if frozen else ArtDirectionProfile.model_validate_json(source.generation['art_direction_profile']).model_dump(mode='json')
                    payload['art_image_composition']={'placement':selected.composition.media_placement if selected.composition else 'balanced','ratio':selected.composition.media_aspect_ratio if selected.composition else 'auto'}
            if request.parameters.mode=='reference_edit':
                _,source_asset=AssetStore(self.store).get(project_id,str(request.parameters.source_asset_id))
                if (source_asset.width,source_asset.height)!=(request.parameters.width,request.parameters.height):raise AssetError('Reference editing preserves source size. Select the actual reference resolution.')
            task = ImageTask(project_id=project_id, project_revision=project.revision, provider=transport.name, input=payload,artifacts={'image_variants_version':1})
            session.add(task); session.flush(); task_id = task.id
        self.mirror(task_id); self.launch(task_id)
        return task_id

    def for_run(self,run_id,resource,parameters,deck,design,art,imagery):
        """Private draft authorization, never exposed by the public start API."""
        from app.db import Run
        from app.schemas import Presentation
        transport=self.transport_for(parameters);self.registry.validate(parameters,transport)
        with self.store.session.begin() as session:
            run=session.get(Run,run_id);project=session.get(Project,run.project_id) if run else None
            if not project or project.deleted_at or run.status!='running' or not run.artifacts.get('visual_assets_version'):raise Conflict('Active visual-asset parent required')
            if project.brief!=run.input or project.updated_at>run.updated_at:raise Conflict('Parent project changed')
            if str(deck.project_id)!=project.id:raise Conflict('Draft belongs to another project')
            expected=next((v for v in run.artifacts.get('asset_plan',{}).get('resources',[]) if v['resource_id']==resource.resource_id),None)
            if not expected or expected['source_hash']!=resource.source_hash or expected['element_id']!=str(resource.element_id) or expected['slide_id']!=str(resource.slide_id):raise Conflict('Resource is absent from the frozen parent plan')
            previous=session.scalar(select(ImageTask).where(ImageTask.project_id==project.id,ImageTask.input['parent_run_id'].as_string()==run_id,ImageTask.input['resource_id'].as_string()==resource.resource_id,ImageTask.input['generation_attempt'].as_integer()==resource.generation_attempt))
            if previous:
                if previous.input['source_hash']!=resource.source_hash:raise Conflict('Resource checkpoint source changed')
                return previous.id
            count=session.scalar(select(func.count()).select_from(ImageAsset).where(ImageAsset.project_id==project.id))
            if count+parameters.variant_count>128:raise AssetError('Project image limit exceeded')
            element=next(e for s in deck.slides if s.id==resource.slide_id for e in s.elements if e.id==resource.element_id)
            AssetStore(self.store).validate_references(session,deck)
            payload=dict(parent_run_id=run_id,resource_id=resource.resource_id,generation_attempt=resource.generation_attempt,source_hash=resource.source_hash,
                slide_id=str(resource.slide_id),element=element.model_dump(mode='json'),baseline_element=element.model_dump(mode='json'),
                parameters=parameters.model_dump(mode='json'),palette_version=1,design_profile=design,
                art_direction_profile=art,art_image_composition=dict(placement=resource.placement,ratio=resource.aspect_ratio),
                imagery_style=imagery,composition_guidance=resource.composition_guidance)
            if getattr(parameters,'prompt_policy','legacy')=='v1':payload.update(prompt_compiler_version='1.0',provider_contract=self.registry.contract(parameters,transport))
            row=ImageTask(project_id=project.id,project_revision=project.revision,provider=transport.name,input=payload,artifacts={'image_variants_version':1})
            session.add(row);session.flush();task_id=row.id
        self.mirror(task_id);return task_id

    def prepare_owned_resume(self,task_id,run_id):
        from app.image_schemas import parse_parameters
        with self.store.session.begin() as session:
            row=session.get(ImageTask,task_id)
            p=parse_parameters(row.input['parameters']);transport=self.transport_for(p)
            self.registry.validate(p,transport,row.input.get('provider_contract'))
            if row.input.get('parent_run_id')!=run_id or row.provider!=transport.name:raise Conflict('Restore original image provider/parent before resume')
            if row.status in ('failed','cancelled') and not row.artifacts.get('remote_unconfirmed'):
                row.artifacts={**row.artifacts,'prompt_id':None,'workflow':None}
            row.status='queued';row.error=None;row.updated_at=now()
        self.mirror(task_id)

    def launch(self, task_id):
        worker = asyncio.create_task(self.execute(task_id), name='image-' + task_id)
        self.tasks[task_id] = worker
        def done(task):
            self.tasks.pop(task_id, None)
            if not task.cancelled() and task.exception(): log.error('Image task handling failed: %s', task.exception())
        worker.add_done_callback(done)

    async def cancel(self, task_id):
        row = self.get(task_id)
        from app.image_schemas import parse_parameters
        provider=self.transport_for(parse_parameters(row.input['parameters']))
        if row.status not in ACTIVE and not row.artifacts.get('remote_unconfirmed'): return
        task = self.tasks.get(task_id)
        if task:
            task.cancel(); await asyncio.gather(task, return_exceptions=True)
        else:
            if row.provider == 'comfyui' and row.artifacts.get('prompt_id'):
                try: await provider.cancel(row.artifacts['prompt_id'])
                except Exception: log.warning('Targeted image cancellation not confirmed task=%s', task_id)
        row = self.get(task_id)
        confirmed = await self.remote_stopped(row.artifacts.get('prompt_id'),provider)
        self.update(task_id, status='cancelled' if confirmed else 'interrupted', artifacts={**row.artifacts, 'remote_unconfirmed': not confirmed}, error=None if confirmed else 'Отмена на сервере пока не подтверждена. Проверьте подключение и повторите остановку')
        if confirmed and provider.name == 'comfyui':
            try:
                async with self.pipeline.resources.lease(provider, task_id): pass
            except Exception: log.warning('Post-cancellation memory release not verified task=%s', task_id)

    async def remote_stopped(self, prompt_id,provider=None):
        provider=provider or self.provider
        if provider.name != 'comfyui' or not prompt_id: return True
        try:
            async with asyncio.timeout(10):
                for _ in range(10):
                    state, _ = await provider.state(prompt_id)
                    if state != 'running': return True
                    await asyncio.sleep(.5)
        except Exception: return False
        return False

    def resume(self, task_id):
        row = self.get(task_id)
        from app.image_schemas import parse_parameters
        p=parse_parameters(row.input['parameters']);self.registry.validate(p,self.transport_for(p),row.input.get('provider_contract'))
        with self.store.session.begin() as session:
            task = session.get(ImageTask, task_id); project = session.get(Project, task.project_id)
            if row.status not in ('failed', 'interrupted', 'cancelled'): raise Conflict('This image task cannot be resumed')
            if task.provider != self.transport_for(p).name: raise Conflict('Restore the original image provider before resuming')
            active = self.pipeline.active_run(session, project.id)
            if project.revision != task.project_revision or active and active.id != task.id: raise Conflict('Project changed or another generation is active. Start a new image instead')
            # Failed/explicitly cancelled remote executions need a new ID. Interrupted jobs adopt their original ID/history.
            if row.status in ('failed', 'cancelled') and not task.artifacts.get('remote_unconfirmed'):
                task.artifacts = {**task.artifacts, 'prompt_id': None, 'workflow': None}
            task.status, task.error, task.updated_at = 'queued', None, now(); task.sequence += 1
        self.mirror(task_id); self.launch(task_id)

    async def execute(self, task_id):
        from app.image_variants import execute
        await execute(self, task_id)

    async def shutdown(self):
        self.closing = True
        tasks = list(self.tasks.values())
        for task in tasks: task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
