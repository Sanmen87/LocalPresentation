"""SQLite-owned image jobs. Result assets are proposals until explicitly applied."""
from __future__ import annotations

import asyncio
import logging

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
        self.tasks = {}
        self.closing = False
        pipeline.images = self
        pipeline.resources.before_lease = self.guard

    async def guard(self, owner_job):
        with self.store.session() as session:
            rows = list(session.scalars(select(ImageTask).where(ImageTask.provider == 'comfyui', ImageTask.artifacts['remote_unconfirmed'].as_boolean() == True)))
        for row in rows:
            if row.id == owner_job: continue
            remote = self.provider if self.provider.name == 'comfyui' else ComfyUI(self.settings, self.pipeline.resources)
            try: state, _ = await remote.state(row.artifacts['prompt_id'])
            except Exception as error: raise ValueError('Не удалось проверить прежнюю задачу ComfyUI. Восстановите подключение и возобновите или остановите её перед использованием GPU') from error
            if state == 'running': raise ValueError('Предыдущая задача ComfyUI ещё использует GPU. Возобновите или остановите её в задачах изображений')
            self.update(row.id, artifacts={**row.artifacts, 'remote_unconfirmed': False})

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
            task = ImageTask(project_id=project_id, project_revision=project.revision, provider=self.provider.name, input=payload,artifacts={'image_variants_version':1})
            session.add(task); session.flush(); task_id = task.id
        self.mirror(task_id); self.launch(task_id)
        return task_id

    def for_run(self,run_id,resource,parameters,deck,design,art,imagery):
        """Private draft authorization, never exposed by the public start API."""
        from app.db import Run
        from app.schemas import Presentation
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
            row=ImageTask(project_id=project.id,project_revision=project.revision,provider=self.provider.name,input=payload,artifacts={'image_variants_version':1})
            session.add(row);session.flush();task_id=row.id
        self.mirror(task_id);return task_id

    def prepare_owned_resume(self,task_id,run_id):
        with self.store.session.begin() as session:
            row=session.get(ImageTask,task_id)
            if row.input.get('parent_run_id')!=run_id or row.provider!=self.provider.name:raise Conflict('Restore original image provider/parent before resume')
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
        if row.status not in ACTIVE and not row.artifacts.get('remote_unconfirmed'): return
        task = self.tasks.get(task_id)
        if task:
            task.cancel(); await asyncio.gather(task, return_exceptions=True)
        else:
            if row.provider == 'comfyui' and row.artifacts.get('prompt_id'):
                try: await self.provider.cancel(row.artifacts['prompt_id'])
                except Exception: log.warning('Targeted image cancellation not confirmed task=%s', task_id)
        row = self.get(task_id)
        confirmed = await self.remote_stopped(row.artifacts.get('prompt_id'))
        self.update(task_id, status='cancelled' if confirmed else 'interrupted', artifacts={**row.artifacts, 'remote_unconfirmed': not confirmed}, error=None if confirmed else 'Отмена на сервере пока не подтверждена. Проверьте подключение и повторите остановку')
        if confirmed and self.provider.name == 'comfyui':
            try:
                async with self.pipeline.resources.lease(self.provider, task_id): pass
            except Exception: log.warning('Post-cancellation memory release not verified task=%s', task_id)

    async def remote_stopped(self, prompt_id):
        if self.provider.name != 'comfyui' or not prompt_id: return True
        try:
            async with asyncio.timeout(10):
                for _ in range(10):
                    state, _ = await self.provider.state(prompt_id)
                    if state != 'running': return True
                    await asyncio.sleep(.5)
        except Exception: return False
        return False

    def resume(self, task_id):
        row = self.get(task_id)
        with self.store.session.begin() as session:
            task = session.get(ImageTask, task_id); project = session.get(Project, task.project_id)
            if row.status not in ('failed', 'interrupted', 'cancelled'): raise Conflict('This image task cannot be resumed')
            if task.provider != self.provider.name: raise Conflict('Restore the original image provider before resuming')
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
