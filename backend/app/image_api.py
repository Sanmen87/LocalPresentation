from uuid import UUID
from sqlalchemy import select
from app.db import ImageTask, image_task_data
from app.image_schemas import ImageStart


def install(app, store, get_project):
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
        if action == 'cancel': await app.state.images.cancel(str(task_id))
        else: app.state.images.resume(str(task_id))
        return image_task_data(app.state.images.get(str(task_id)))
