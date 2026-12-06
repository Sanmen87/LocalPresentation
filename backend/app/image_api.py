from uuid import UUID
from sqlalchemy import select
from app.db import ImageTask, image_task_data
from app.image_schemas import ImageStart
from app.asset_contracts import AssetChoice,AssetRetry
from app.schemas import RevisionRequest


def install(app, store, get_project):
    @app.get('/api/image-providers')
    async def providers(refresh:bool=False):
        return await app.state.images.registry.catalog(app.state.images.provider,refresh)
    @app.get('/api/projects/{project_id}/assets/images')
    async def library(project_id:UUID):
        from app.image_library import project_images
        from app.assets import AssetStore
        with store.session() as session:
            get_project(session,str(project_id))
            return project_images(session,str(project_id),lambda aid:AssetStore(store).get(str(project_id),aid)[0])

    @app.post('/api/runs/{run_id}/assets/{resource_id}/regenerate',status_code=202)
    async def regenerate_asset(run_id:UUID,resource_id:str,request:AssetRetry):
        from app.asset_contracts import parse_plan
        from app.db import Run,now
        from app.pipeline import Conflict
        with store.session.begin() as session:
            run=session.get(Run,str(run_id))
            if not run:raise KeyError('Run not found')
            project=get_project(session,run.project_id)
            if project.revision!=request.revision or project.brief!=run.input or run.status!='awaiting_selection':raise Conflict('Wait for a selection checkpoint before regenerating a resource')
            plan=parse_plan(run.artifacts['asset_plan']);r=next((v for v in plan.resources if v.resource_id==resource_id),None)
            if not r or r.provider in ('native','existing') or r.generation_attempt>=5:raise Conflict('This resource cannot be regenerated here')
            if str(r.job_id)!=str(request.expected_job_id):raise Conflict('Gallery changed. Review the current images before regenerating.')
            if r.job_id:
                job=session.get(ImageTask,str(r.job_id))
                if job.status in ('queued','running') or job.artifacts.get('remote_unconfirmed'):raise Conflict('Resource job is still active')
                r.provenance.setdefault('previous_job_ids',[]).append(str(r.job_id))
            r.generation_attempt+=1;r.job_id=None;r.selected_variant=None;r.status='planned'
            run.artifacts={**run.artifacts,'asset_plan':plan.model_dump(mode='json')};run.status='queued';run.updated_at=now();run.sequence+=1;pid=run.project_id
        store.mirror(pid);app.state.pipeline.launch(str(run_id));return {'queued':True}

    @app.post('/api/runs/{run_id}/assets/select')
    async def select_asset(run_id: UUID,request: AssetChoice):
        from app.asset_contracts import parse_plan
        from app.db import Run,Project,now
        from app.pipeline import Conflict
        from app.image_variants import choices
        with store.session.begin() as session:
            run=session.get(Run,str(run_id))
            if not run:raise KeyError('Run not found')
            project=get_project(session,run.project_id)
            if project.revision!=request.revision or project.brief!=run.input or run.status!='awaiting_selection':raise Conflict('Resource selection is stale or generation is active')
            plan=parse_plan(run.artifacts['asset_plan']);r=next((v for v in plan.resources if v.resource_id==request.resource_id),None)
            if not r or r.status not in ('awaiting_selection','ready','omitted') or not r.job_id:raise Conflict('Resource has no selection gallery')
            if str(r.job_id)!=str(request.expected_job_id):raise Conflict('Gallery changed. Review the current images before selecting.')
            task=session.get(ImageTask,str(r.job_id))
            if not task or task.input.get('parent_run_id')!=run.id or task.status!='completed':raise Conflict('Resource job is incomplete')
            if request.variant is None:
                if r.required:raise Conflict('A required resource cannot be omitted')
                r.status='omitted';r.selected_variant=None;r.reason='Optional image omitted by explicit user choice'
            else:
                if not any(v['index']==request.variant for v in choices(task.result)):raise Conflict('Variant is unavailable')
                r.selected_variant=request.variant;r.status='ready'
            run.artifacts={**run.artifacts,'asset_plan':plan.model_dump(mode='json')};run.updated_at=now();run.sequence+=1
            pid=run.project_id
        store.mirror(pid)
        return {'selected':True}

    @app.get('/api/images/status')
    async def status(refresh: bool = False):
        return await app.state.images.status(refresh)

    @app.get('/api/projects/{project_id}/image-tasks')
    async def tasks(project_id: UUID):
        with store.session() as session:
            get_project(session, str(project_id))
            return [image_task_data(row) for row in session.scalars(select(ImageTask).where(ImageTask.project_id == str(project_id)).order_by(ImageTask.created_at.desc()).limit(30))]

    @app.post('/api/projects/{project_id}/image-tasks', status_code=202)
    async def start(project_id: UUID, request: ImageStart):
        task_id = app.state.images.start(str(project_id), request)
        return image_task_data(app.state.images.get(task_id))

    @app.post('/api/projects/{project_id}/image-tasks/{task_id}/{action}', status_code=202)
    async def control(project_id: UUID, task_id: UUID, action: str):
        row = app.state.images.get(str(task_id))
        if row.project_id != str(project_id) or action not in ('cancel', 'resume'): raise KeyError('Image task not found')
        if row.input.get('parent_run_id'):
            from app.pipeline import Conflict
            raise Conflict('This image belongs to a presentation run. Use its cancel/resume controls.')
        if action == 'cancel': await app.state.images.cancel(str(task_id))
        else: app.state.images.resume(str(task_id))
        return image_task_data(app.state.images.get(str(task_id)))
