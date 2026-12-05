import asyncio
import hashlib
from typing import Literal
from urllib.parse import quote
from uuid import UUID

from fastapi import HTTPException, Query, Request
from fastapi.responses import Response
from sqlalchemy import select

from app.assets import AssetError
from app.db import PendingFilePurge, ProjectFile, now, project_data
from app.documents import DocumentStore, extract_document, file_data
from app.regeneration import cancellable
from app.schemas import Brief, ReferenceAnalysisRequest, ReferenceUpdate, StyleObservation, StyleProfile, StyleProfileUpdate, TemplateSpec
from app.style_profiles import derive_profile


def install(app, store, settings, get_project, editable):
    files = DocumentStore(store)

    def touched(project):
        project.revision += 1; project.updated_at = now()

    def mirror(project_id):
        store.mirror(project_id)
        with store.session() as session: files.mirror(session, project_id)

    @app.get('/api/projects/{project_id}/files')
    async def list_files(project_id: UUID):
        with store.session() as session:
            get_project(session, str(project_id))
            return [file_data(row) for row in session.scalars(select(ProjectFile).where(ProjectFile.project_id == str(project_id)).order_by(ProjectFile.created_at))]

    @app.post('/api/projects/{project_id}/files', status_code=201)
    async def upload(project_id: UUID, request: Request, revision: int = Query(ge=1), role: Literal['source', 'reference'] = 'reference', name: str = Query(min_length=1, max_length=200)):
        with store.session() as session: editable(session, str(project_id), revision)
        content = await request.body()
        extracted, mime = await cancellable(request, extract_document(content, name, role))
        with store.session.begin() as session:
            project = editable(session, str(project_id), revision)
            result = files.create(session, str(project_id), name, role, content, extracted, mime); touched(project)
            result['project_revision'] = project.revision
        mirror(str(project_id))
        return result

    @app.get('/api/projects/{project_id}/files/{file_id}')
    async def details(project_id: UUID, file_id: UUID):
        with store.session() as session:
            get_project(session, str(project_id)); return file_data(files.get(session, project_id, file_id), True)

    @app.get('/api/projects/{project_id}/files/{file_id}/preview/{page}')
    async def preview(project_id: UUID, file_id: UUID, page: int):
        with store.session() as session:
            get_project(session, str(project_id)); data, mime = files.preview(files.get(session, project_id, file_id), page)
        return Response(data, media_type=mime, headers={'Content-Security-Policy': "default-src 'none'; sandbox"})

    @app.get('/api/projects/{project_id}/files/{file_id}/download')
    async def original(project_id: UUID, file_id: UUID):
        with store.session() as session:
            get_project(session, str(project_id)); row = files.get(session, project_id, file_id)
            if hashlib.sha256(row.original).hexdigest() != row.sha256: raise AssetError('Файл повреждён')
            return Response(row.original, media_type='application/octet-stream', headers={'Content-Disposition': "attachment; filename*=UTF-8''" + quote(row.name, safe=''), 'Content-Security-Policy': "default-src 'none'; sandbox"})

    @app.put('/api/projects/{project_id}/files/{file_id}')
    async def update(project_id: UUID, file_id: UUID, update: ReferenceUpdate):
        with store.session.begin() as session:
            project = editable(session, str(project_id), update.revision); row = files.get(session, project_id, file_id)
            if update.settings.scope == 'element':
                deck = project.presentation or {}
                position = next((i + 1 for i, s in enumerate(deck.get('slides', [])) if any(str(e['id']) == str(update.settings.element_id) for e in s['elements'])), None)
                if position is None:
                    raise AssetError('Целевой блок отсутствует в этом проекте')
                update.settings.element_slide = position
            row.settings = update.settings.model_dump(mode='json'); files.recount(session, row); touched(project)
            result = {**file_data(row), 'project_revision': project.revision}
        mirror(str(project_id)); return result

    @app.delete('/api/projects/{project_id}/files/{file_id}')
    async def delete(project_id: UUID, file_id: UUID, revision: int = Query(ge=1)):
        with store.session.begin() as session:
            project = editable(session, str(project_id), revision); row = files.get(session, project_id, file_id)
            session.add(PendingFilePurge(id=row.id, project_id=str(project_id))); session.delete(row); touched(project)
            new_revision = project.revision
        files.purge(); mirror(str(project_id))
        return {'deleted': True, 'project_revision': new_revision}

    @app.post('/api/projects/{project_id}/files/{file_id}/import-source')
    async def import_source(project_id: UUID, file_id: UUID, revision: int = Query(ge=1)):
        with store.session.begin() as session:
            project = editable(session, str(project_id), revision); row = files.get(session, project_id, file_id)
            text = row.extracted['text']
            if not text.strip(): raise AssetError('В файле нет извлечённого текста; для сканов нужен текстовый слой')
            brief = Brief.model_validate(project.brief)
            combined = brief.source_text + ('\n\n' if brief.source_text else '') + text
            if len(combined) > 200000: raise AssetError('Общий исходный текст превышает 200 000 символов; файл не добавлен')
            project.brief = brief.model_copy(update={'source_text': combined}).model_dump(mode='json'); touched(project)
            if project.storyboard: project.storyboard = {**project.storyboard, 'status': 'draft'}
            result = project_data(project)
        store.mirror(str(project_id)); return result

    @app.post('/api/projects/{project_id}/files/{file_id}/analyze')
    async def analyze(project_id: UUID, file_id: UUID, update: ReferenceAnalysisRequest, request: Request):
        with store.session() as session:
            project = editable(session, str(project_id), update.revision); row = files.get(session, project_id, file_id)
            if row.role != 'reference': raise AssetError('Vision-анализ доступен для визуальных референсов')
            if row.analysis and row.analysis.get('version') == ('2.0' if update.art_direction else '1.0') and row.analysis.get('sha256') == row.sha256 and not update.force and row.analysis['page'] == update.page and row.analysis['provider'] == settings.provider and row.analysis['model'] == settings.selected_model:
                return {**file_data(row), 'project_revision': project.revision, 'cached': True}
            image, mime = files.preview(row, update.page)
            sha, context = row.sha256, project.brief.get('context_tokens')
        provider = app.state.pipeline.registry.get(settings.provider, context)
        async def work():
            async with app.state.pipeline.resources.lease(provider):
                async with asyncio.timeout(settings.inference_timeout): return await provider.analyze_reference(image, mime,art_direction=True) if update.art_direction else await provider.analyze_reference(image,mime)
        try: observation = StyleObservation.model_validate(await cancellable(request, work()))
        except TimeoutError as error: raise HTTPException(504, 'Vision-модель не ответила вовремя; прежний анализ сохранён') from error
        except ValueError as error: raise AssetError(str(error)) from error
        if update.art_direction and observation.art_direction is None:raise AssetError('Reference analysis did not return typed art observations; previous analysis preserved')
        with store.session.begin() as session:
            project = editable(session, str(project_id), update.revision); row = files.get(session, project_id, file_id)
            row.analysis = {'version': '2.0' if update.art_direction else '1.0', 'observation': observation.model_dump(mode='json'), 'sha256': sha, 'page': update.page,
                            'provider': settings.provider, 'model': settings.selected_model, 'created_at': now()}
            files.recount(session, row); touched(project); result = {**file_data(row), 'project_revision': project.revision, 'cached': False}
        mirror(str(project_id)); return result

    @app.post('/api/projects/{project_id}/style-profile/derive')
    async def derive(project_id: UUID, revision: int = Query(ge=1)):
        with store.session() as session:
            editable(session, str(project_id), revision)
            rows = list(session.scalars(select(ProjectFile).where(ProjectFile.project_id == str(project_id))))
            try: return derive_profile(rows).model_dump(mode='json')
            except ValueError as error: raise AssetError(str(error)) from error

    @app.put('/api/projects/{project_id}/style-profile')
    async def save_profile(project_id: UUID, update: StyleProfileUpdate):
        with store.session.begin() as session:
            project = editable(session, str(project_id), update.revision)
            project.style_profile = update.profile.model_dump(mode='json'); touched(project); result = project_data(project)
        store.mirror(str(project_id)); return result

    @app.get('/api/templates/{template_id}/manifest')
    async def manifest(template_id: UUID):
        from app.db import DesignTemplate
        with store.session() as session:
            row = session.get(DesignTemplate, str(template_id))
            if row is None: raise KeyError('Template not found')
            from app.templates import template_spec
            from app.themes import all_layouts
            spec = template_spec(row)
            return {'manifest_version': spec.version, 'id': row.id, 'revision': row.revision, 'name': row.name, 'category': row.category,
                'canvas': {'width': 1280, 'height': 720}, 'layouts': list(all_layouts(spec)),
                'template_version': spec.version, 'variants': [v.model_dump(mode='json') for v in spec.variants],
                'tokens': spec.tokens.model_dump(mode='json') if spec.tokens else spec.theme.model_dump(mode='json'), 'blocks': sorted({b.element.kind for layout in all_layouts(spec).values() for b in layout.elements}),
                'constraints': {'max_elements': 30, 'title_characters': 120, 'body_bullets': 3}, 'font_count': len(row.fonts),
                'source_provider': spec.source_provider, 'style_profile': spec.style_profile.model_dump(mode='json') if spec.style_profile else None}
