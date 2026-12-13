from __future__ import annotations

import asyncio
import hmac
import json
import logging
from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
from sqlalchemy import delete, select
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.core import Settings, atomic_write
from app.assets import AssetError, AssetStore, MAX_UPLOAD, normalize_image
from app.db import DesignTemplate, FontAsset, ImageAsset, ImageTask, PendingPurge, PendingTemplatePurge, Project, Run, Store, font_data, image_task_data, now, project_data, run_data
from app.fonts import FontStore, MAX_FONT_UPLOAD, normalize_font
from app.pipeline import ACTIVE, Conflict, Pipeline
from app.renderers.engine import browser_available, export_pdf, export_png, inspect_layout, render_html
from app.schemas import AITrace, Brief, BriefUpdate, ElementPatch, ImagePrompt, ImagePromptRequest, Presentation, PresentationUpdate, RegenerateRequest, SaveTemplateRequest, SlideRewrite, TemplateCategoryUpdate
from app.schemas import ResolveFontRequest
from app.templates import TemplateStore, summary as template_summary
from app.regeneration import cancellable, context as regeneration_context, proposal
from app.materials import context_settings
from app.template_packages import TemplatePackage, export_package, import_package, validate_package

log = logging.getLogger(__name__)


class JsonFormatter(logging.Formatter):
    def format(self, record):
        value = {"time": self.formatTime(record), "level": record.levelname, "logger": record.name, "message": record.getMessage()}
        if record.exc_info:
            value["exception"] = self.formatException(record.exc_info)
        return json.dumps(value, ensure_ascii=False)


def create_app(settings: Settings | None = None):
    settings = settings or Settings()
    store = Store(settings.data_dir)
    assets = AssetStore(store)
    fonts = FontStore(store)
    templates = TemplateStore(store)

    @asynccontextmanager
    async def lifespan(app):
        store.migrate()
        store.recover()
        app.state.pipeline = Pipeline(store, settings)
        from app.image_jobs import ImageJobs
        app.state.images = ImageJobs(store, settings, app.state.pipeline)
        app.state.browser_available = await asyncio.to_thread(browser_available)
        yield
        await app.state.images.shutdown()
        await app.state.pipeline.shutdown()
        store.engine.dispose()

    app = FastAPI(title="Local Presentation Studio", version="0.1.0", lifespan=lifespan)
    app.state.store = store
    app.state.settings = settings
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "[::1]", "backend", "testserver"])

    @app.middleware("http")
    async def security(request: Request, call_next):
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            limit = MAX_UPLOAD if request.method == "POST" and request.url.path.endswith(("/assets/images", '/files')) else 1024 * 1024
            if request.method == "POST" and request.url.path.endswith("/assets/fonts"):
                limit = MAX_FONT_UPLOAD
            if request.method == "PUT" and request.url.path.endswith("/presentation"):
                limit = 8 * 1024 * 1024
            if request.method == "POST" and request.url.path.endswith(("/regenerate", "/templates", '/style-preview')):
                limit = 8 * 1024 * 1024
            if request.method=='POST' and request.url.path=='/api/templates/import':limit=8*1024*1024
            if request.method == "POST" and request.url.path == "/api/projects" or request.method == "PUT" and request.url.path.endswith("/brief"):
                limit = 4 * 1024 * 1024
            if '/storyboard' in request.url.path:
                limit = 4 * 1024 * 1024
            origin = request.headers.get("origin")
            if origin and origin not in settings.allowed_origins:
                return JSONResponse({"detail": "Origin is not allowed"}, status_code=403)
            length = request.headers.get("content-length")
            try:
                too_large = length is not None and int(length) > limit
            except ValueError:
                return JSONResponse({"detail": "Invalid content length"}, status_code=400)
            if too_large:
                return JSONResponse({"detail": f"Request body exceeds {limit // (1024 * 1024)} MiB"}, status_code=413)
            # Bound actual bytes as well, including chunked requests without a
            # Content-Length header. Starlette replays the cached body downstream.
            chunks, total = [], 0
            async for chunk in request.stream():
                total += len(chunk)
                if total > limit:
                    return JSONResponse({"detail": f"Request body exceeds {limit // (1024 * 1024)} MiB"}, status_code=413)
                chunks.append(chunk)
            request._body = b"".join(chunks)
        if settings.api_token and request.url.path != "/api/health":
            authorization = request.headers.get("authorization", "")
            if not hmac.compare_digest(authorization, f"Bearer {settings.api_token}"):
                return JSONResponse({"detail": "API token required"}, status_code=401)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(Conflict)
    async def conflict_handler(_, error):
        return JSONResponse({"detail": str(error)}, status_code=409)

    @app.exception_handler(AssetError)
    async def asset_error_handler(_, error):
        return JSONResponse({"detail": str(error)}, status_code=422)

    @app.exception_handler(KeyError)
    async def missing_handler(_, error):
        return JSONResponse({"detail": str(error.args[0])}, status_code=404)

    def get_project(session, project_id: str):
        project = session.get(Project, project_id)
        if project is None or project.deleted_at:
            raise KeyError("Project not found")
        return project

    def editable(session, project_id, revision):
        project = get_project(session, project_id)
        if app.state.pipeline.active_run(session, project_id):
            raise Conflict("Wait for generation to finish or cancel it before editing")
        if project.revision != revision:
            raise Conflict("Project changed. Reload before saving")
        return project

    def get_deck(project_id):
        with store.session() as session:
            project = get_project(session, str(project_id))
            if project.presentation is None:
                raise HTTPException(409, "Generate a presentation first")
            return Presentation.model_validate(project.presentation), project.revision

    from app.reference_api import install as install_reference_routes
    install_reference_routes(app, store, settings, get_project, editable)
    from app.workflow_api import install as install_workflow_routes
    install_workflow_routes(app, store, settings, get_project, editable)
    from app.image_api import install as install_image_routes
    install_image_routes(app, store, get_project)

    @app.get("/api/health")
    async def health():
        with store.engine.connect() as connection:
            from sqlalchemy import text
            connection.execute(text("SELECT 1"))
        return {"status": "ok", "version": "0.1.0", "provider": settings.provider, "mock": settings.provider == "mock",
                "pdf_available": app.state.browser_available}

    @app.get("/api/system")
    async def system():
        provider = app.state.pipeline.registry.get(settings.provider)
        provider_status = await provider.status() if hasattr(provider, "status") else None
        return {**app.state.pipeline.resources.snapshot(), "provider": settings.provider, "model": settings.selected_model,
                "provider_status": provider_status,
                "generation_config": {"context_default": settings.lmstudio_context_length if settings.provider == "lmstudio" else settings.ollama_context_length,
                                      "output_tokens": settings.lmstudio_max_tokens if settings.provider == "lmstudio" else 4096, "context_app_max": 262144},
                "mock": settings.provider == "mock", "pdf_available": app.state.browser_available}

    @app.get("/api/projects")
    async def projects(trashed: bool = False):
        with store.session() as session:
            return [{**project_data(project), "brief": {**project.brief, "topic": project.brief["topic"][:600], "source_text": ""},
                     "source_characters": len(project.brief.get("source_text", "")), "topic_characters": len(project.brief["topic"]),
                     "presentation": None, 'style_profile': None, 'storyboard': None, "has_presentation": project.presentation is not None,
                     "preview_slide_id": project.presentation["slides"][0]["id"] if project.presentation else None,
                     "slide_count": len(project.presentation["slides"]) if project.presentation else 0}
                    for project in session.scalars(select(Project).where(Project.deleted_at.is_not(None) if trashed else Project.deleted_at.is_(None)).order_by(Project.updated_at.desc()))]

    @app.get("/api/templates")
    async def list_templates():
        with store.session() as session:
            from app.catalog import order_summaries
            return order_summaries([template_summary(row) for row in session.scalars(select(DesignTemplate).order_by(DesignTemplate.created_at.desc()))])

    @app.get('/api/templates/{template_id}/package')
    async def portable_template(template_id: UUID):
        with store.session() as session:return export_package(store,session,template_id).model_dump(mode='json')

    @app.post('/api/templates/professional')
    async def install_professional():
        from app.professional_collection import collection
        packages=await asyncio.to_thread(collection)
        with store.session.begin() as session:
            installed={r.spec['professional']['key'] for r in session.scalars(select(DesignTemplate)) if r.spec.get('professional')}
            added=[import_package(store,session,p,validate_package(p)) for p in packages if p.spec.professional.key not in installed]
        templates.mirror()
        return added

    @app.post('/api/templates/import',status_code=201)
    async def import_portable_template(package: TemplatePackage):
        normalized=await asyncio.to_thread(validate_package,package)
        with store.session.begin() as session:result=import_package(store,session,package,normalized)
        templates.mirror();return result

    @app.post("/api/projects/{project_id}/templates", status_code=201)
    async def save_template(project_id: UUID, update: SaveTemplateRequest):
        if update.presentation.project_id != project_id:
            raise HTTPException(422, "Presentation belongs to another project")
        with store.session.begin() as session:
            project = editable(session, str(project_id), update.revision)
            assets.validate_references(session, update.presentation); fonts.validate_references(session, update.presentation)
            result = templates.create(session, project, update)
        templates.mirror()
        return result

    @app.delete("/api/templates/{template_id}")
    async def delete_template(template_id: UUID, revision: int = Query(ge=1)):
        with store.session.begin() as session:
            row = session.get(DesignTemplate, str(template_id))
            if row is None: raise KeyError("Template not found")
            if row.revision != revision: raise Conflict("Template changed. Reload the library")
            session.add(PendingTemplatePurge(template_id=row.id)); session.delete(row)
        removed = await asyncio.to_thread(templates.recover, str(template_id))
        return JSONResponse({"deleted": True, "files_removed": removed, "cleanup_pending": not removed}, status_code=200 if removed else 202)

    @app.patch('/api/templates/{template_id}/category')
    async def move_template(template_id: UUID, update: TemplateCategoryUpdate):
        with store.session.begin() as session:
            row = session.get(DesignTemplate, str(template_id))
            if row is None: raise KeyError('Template not found')
            if row.revision != update.revision: raise Conflict('Template changed. Reload the library')
            row.category = update.category
            row.revision += 1
            result = template_summary(row)
        templates.mirror()
        return result

    @app.post("/api/projects/{project_id}/regenerate")
    async def regenerate_scope(project_id: UUID, update: RegenerateRequest, request: Request):
        if update.presentation.project_id != project_id:
            raise HTTPException(422, "Presentation belongs to another project")
        if update.presentation.canvas:
            raise HTTPException(409,'Scoped LLM rewriting/tool editing is not enabled for canvas-base.v1; use manual editing or regenerate page design')
        slide = next((slide for slide in update.presentation.slides if slide.id == update.slide_id), None)
        if slide is None or update.element_id is not None and not any(el.id == update.element_id for el in slide.elements):
            raise HTTPException(422, "Selected slide or block is absent")
        with store.session() as session:
            project = editable(session, str(project_id), update.revision)
            brief = Brief.model_validate(project.brief)
            assets.validate_references(session, update.presentation); fonts.validate_references(session, update.presentation)
        payload = regeneration_context(brief, update.presentation, slide, update.element_id)
        from app.providers.requests import check_requested_scope
        chosen_context, chosen_output = context_settings(settings, settings.provider, brief)
        budget = (chosen_context - min(chosen_output, chosen_context - 1024) - 512) * 3
        if len(json.dumps(payload, ensure_ascii=False)) + len(update.instruction) > budget:
            raise HTTPException(422, "Too much slide content for the local model context. Select one block or increase the configured context")
        schema = ElementPatch if update.element_id else SlideRewrite
        if update.method=='tools' and update.element_id is not None:raise HTTPException(422,'Инструментальный режим работает с целым текущим слайдом')
        provider = app.state.pipeline.registry.get(settings.provider, brief.context_tokens)
        async def generate_proposal():
            async with asyncio.timeout(settings.inference_timeout):
                async with app.state.pipeline.resources.lease(provider):
                    if update.method=='tools':
                        from app.slide_tools import run as run_slide_tools
                        return await run_slide_tools(provider,update.presentation,slide,update.instruction,assets.loader(str(project_id)),fonts.loader(str(project_id)))
                    return await provider.regenerate(payload, update.instruction, schema, lambda result: proposal(slide, check_requested_scope(payload, update.instruction, result), update.element_id, theme=update.presentation.theme))
        try:
            result = await cancellable(request, generate_proposal())
        except HTTPException:
            raise
        except TimeoutError:
            raise HTTPException(504, "Scoped generation timed out; the original slide was preserved")
        except Exception:
            log.exception("scoped_regeneration_failed project=%s slide=%s", project_id, slide.id)
            raise HTTPException(503, "The local model could not produce a valid change. Try a more specific instruction")
        trace = AITrace(provider=settings.provider, model=settings.selected_model[:300], instruction=update.instruction, created_at=now())
        tool_trace=[];design_checks=None
        if update.method=='tools':
            candidate,tool_trace,design_checks=result;candidate.ai=trace
            old={e.id:e for e in slide.elements}
            for e in candidate.elements:
                if (e.id not in old or e!=old[e.id]) and not (e.protection and e.protection.content):e.ai=trace
        else:candidate = proposal(slide, check_requested_scope(payload, update.instruction, result), update.element_id, trace, theme=update.presentation.theme)
        updated_deck = update.presentation.model_copy(deep=True)
        updated_deck.slides = [candidate if item.id == candidate.id else item for item in updated_deck.slides]
        updated_deck = Presentation.model_validate(updated_deck.model_dump())
        if update.presentation.generation.get('typography_version')=='2.0':
            from app.typography_fonts import audit_deck
            await asyncio.to_thread(audit_deck,updated_deck,fonts.loader(str(project_id)))
        with store.session() as session:
            editable(session, str(project_id), update.revision)
            assets.validate_references(session, updated_deck); fonts.validate_references(session, updated_deck)
        return {"slide": candidate.model_dump(mode="json"), "element_id": str(update.element_id) if update.element_id else None,
                "provider": settings.provider, "model": settings.selected_model, "mock": settings.provider == "mock",'tool_trace':tool_trace,'design_checks':design_checks}

    @app.delete("/api/projects/{project_id}")
    async def trash_project(project_id: UUID, revision: int = Query(ge=1)):
        with store.session.begin() as session:
            project = editable(session, str(project_id), revision)
            project.deleted_at = project.updated_at = now()
            project.revision += 1
            result = project_data(project)
        store.mirror(str(project_id))
        return result

    @app.post("/api/projects/{project_id}/restore")
    async def restore_project(project_id: UUID, revision: int = Query(ge=1)):
        with store.session.begin() as session:
            project = session.get(Project, str(project_id))
            if project is None or project.deleted_at is None:
                raise KeyError("Project not found in trash")
            if project.revision != revision:
                raise Conflict("Project changed. Reload before restoring")
            project.deleted_at = None
            project.updated_at = now()
            project.revision += 1
            result = project_data(project)
        store.mirror(str(project_id))
        return result

    @app.delete("/api/projects/{project_id}/permanent")
    async def permanently_delete(project_id: UUID, revision: int = Query(ge=1)):
        pid = str(project_id)
        with store.session.begin() as session:
            project = session.get(Project, pid)
            if project is None:
                raise KeyError("Project not found")
            if project.deleted_at is None:
                raise Conflict("Move the project to trash before deleting permanently")
            if project.revision != revision or app.state.pipeline.active_run(session, pid):
                raise Conflict("Project changed or generation is active. Reload before deleting")
            session.add(PendingPurge(project_id=pid))
            from app.db import ProjectFile
            for model in (ImageTask, FontAsset, ImageAsset, Run, ProjectFile):
                session.execute(delete(model).where(model.project_id == pid))
            session.delete(project)
        # A committed tombstone survives crashes and retries filesystem cleanup
        # on startup. No directory is deleted before authoritative DB commit.
        removed = await asyncio.to_thread(store.finish_purges, pid)
        return JSONResponse({"deleted": True, "files_removed": removed, "cleanup_pending": not removed}, status_code=200 if removed else 202)

    @app.post("/api/projects/{project_id}/image-prompt")
    async def image_prompt(project_id: UUID, request: ImagePromptRequest):
        with store.session() as session:
            project=editable(session, str(project_id), request.revision)
            brief = Brief.model_validate(project.brief)
            source=request.presentation or (Presentation.model_validate(project.presentation) if project.presentation else None)
            if source:
                if source.project_id!=project_id:raise HTTPException(422,'Presentation belongs to another project')
                assets.validate_references(session,source);fonts.validate_references(session,source)
                if request.slide_id and not any(s.id==request.slide_id for s in source.slides):raise HTTPException(422,'Slide is absent')
                from app.design_system import profile_from_deck,profile_guidance
                design_context=profile_guidance(profile_from_deck(source))
                if source.generation.get('art_direction_profile'):
                    from app.art_direction import from_deck,for_slide,image_hint
                    design_context['art_direction']=image_hint(for_slide(source,request.slide_id) if request.slide_id else from_deck(source))
                if request.slide_id:
                    selected=next(s for s in source.slides if s.id==request.slide_id)
                    design_context['slide_background']=selected.background or source.theme.background
                request=request.model_copy(update={'style_context':design_context})
            else:request=request.model_copy(update={'style_context':{}})
        provider = app.state.pipeline.registry.get(settings.provider, brief.context_tokens)
        try:
            async with asyncio.timeout(settings.inference_timeout):
                async with app.state.pipeline.resources.lease(provider):
                    result = ImagePrompt.model_validate(await provider.image_prompt(brief, request))
        except TimeoutError:
            raise HTTPException(504, "Image prompt generation timed out; try again")
        except Exception:
            log.exception("image_prompt_generation_failed project=%s", project_id)
            raise HTTPException(503, "Could not generate an image prompt. Check the local model connection and backend logs")
        with store.session() as session:
            editable(session, str(project_id), request.revision)
        return {**result.model_dump(), "provider": settings.provider, "mock": settings.provider == "mock"}

    @app.post("/api/projects", status_code=201)
    async def create_project(brief: Brief):
        with store.session.begin() as session:
            project = Project(brief=brief.model_dump(mode="json"))
            session.add(project)
            session.flush()
            project.brief = templates.attach(session, project, brief).model_dump(mode="json")
            result = project_data(project)
        store.mirror(result["id"])
        return result

    @app.get("/api/projects/{project_id}")
    async def read_project(project_id: UUID):
        with store.session() as session:
            return project_data(get_project(session, str(project_id)))

    @app.put("/api/projects/{project_id}/brief")
    async def update_brief(project_id: UUID, update: BriefUpdate):
        with store.session.begin() as session:
            project = editable(session, str(project_id), update.revision)
            brief = Brief.model_validate(update.model_dump(exclude={"revision"}))
            from app.canvas import CanvasContext
            if project.presentation and CanvasContext.resolve(brief.canvas).sha256!=CanvasContext.resolve(project.brief.get('canvas')).sha256:
                raise Conflict('Canvas format is fixed for a filled project; create a new project or an explicit adaptation proposal')
            project.brief = templates.attach(session, project, brief).model_dump(mode="json")
            if project.storyboard: project.storyboard = {**project.storyboard, 'status': 'draft'}
            project.revision += 1
            project.updated_at = now()
            result = project_data(project)
        store.mirror(str(project_id))
        return result

    @app.put("/api/projects/{project_id}/presentation")
    async def update_presentation(project_id: UUID, update: PresentationUpdate):
        if update.presentation.project_id != project_id:
            raise HTTPException(422, "Presentation belongs to another project")
        with store.session.begin() as session:
            project = editable(session, str(project_id), update.revision)
            from app.canvas import CanvasContext
            previous=Presentation.model_validate(project.presentation) if project.presentation else None
            owning=CanvasContext.from_presentation(previous) if previous else CanvasContext.resolve(project.brief.get('canvas'))
            if owning.sha256!=CanvasContext.from_presentation(update.presentation).sha256:
                raise Conflict('Canvas format is fixed for this project; geometry adaptation requires a separate proposal')
            assets.validate_references(session, update.presentation)
            fonts.validate_references(session, update.presentation)
            project.presentation = update.presentation.model_dump(mode="json")
            project.revision += 1
            project.updated_at = now()
            result = project_data(project)
        store.mirror(str(project_id))
        return result

    @app.post("/api/projects/{project_id}/assets/images", status_code=201)
    async def upload_image(project_id: UUID, request: Request, revision: int = Query(ge=1), name: str = Query(default="image", min_length=1, max_length=200)):
        with store.session() as session:
            editable(session, str(project_id), revision)
        media_type = request.headers.get("content-type", "").split(";", 1)[0].lower()
        normalized = await asyncio.to_thread(normalize_image, await request.body(), media_type)
        with store.session.begin() as session:
            # Decoding yields the event loop; recheck revision and run ownership.
            editable(session, str(project_id), revision)
            result = assets.create(session, str(project_id), name, normalized)
        store.mirror(str(project_id))
        return result

    @app.get("/api/projects/{project_id}/assets/images/{asset_id}")
    async def read_image(project_id: UUID, asset_id: UUID):
        with store.session() as session:
            get_project(session, str(project_id))
        content, asset = assets.get(str(project_id), str(asset_id))
        return Response(content, media_type=asset.media_type, headers={"Content-Disposition": "inline"})

    @app.get("/api/projects/{project_id}/assets/fonts")
    async def list_fonts(project_id: UUID):
        with store.session() as session:
            get_project(session, str(project_id))
            from app.typography_fonts import describe,public
            return [{**font_data(asset),**public(describe(fonts.get(str(project_id),asset.id)))} for asset in session.scalars(select(FontAsset).where(FontAsset.project_id == str(project_id)).order_by(FontAsset.created_at))]

    @app.get('/api/typography')
    async def typography_catalog():
        from app.typography_policy import PAIRS,policy
        from app.typography_fonts import FILES,local_face,describe,public
        def catalog():
            faces=[]
            for family in FILES:
                try:
                    meta=describe(local_face(family,400).read_bytes());faces.append(dict(requested_family=family,available=True,substitution=meta['family']!=family,**public(meta)))
                except ValueError as error:faces.append(dict(requested_family=family,available=False,error=str(error)))
            return {'version':'2.0','profiles':{name:policy(name).model_dump(mode='json') for name in PAIRS},'pairs':PAIRS,'local_faces':faces}
        return await asyncio.to_thread(catalog)

    @app.post('/api/projects/{project_id}/assets/fonts/resolve',status_code=201)
    async def resolve_typography_font(project_id:UUID,request:ResolveFontRequest):
        from app.typography_fonts import Registry
        with store.session() as s:editable(s,str(project_id),request.revision)
        result=await asyncio.to_thread(Registry(store,str(project_id)).resolve,request.family,request.weight,guard=lambda s:editable(s,str(project_id),request.revision))
        store.mirror(str(project_id));return result

    @app.post("/api/projects/{project_id}/assets/fonts", status_code=201)
    async def upload_font(project_id: UUID, request: Request, revision: int = Query(ge=1), name: str = Query(default="font", min_length=1, max_length=200)):
        with store.session() as session:
            editable(session, str(project_id), revision)
        normalized = await asyncio.to_thread(normalize_font, await request.body(), request.headers.get("content-type", "").split(";", 1)[0].lower())
        with store.session.begin() as session:
            editable(session, str(project_id), revision)
            result = fonts.create(session, str(project_id), name, normalized)
        from app.typography_fonts import describe,public
        result={**result,**public(describe(normalized[0]))}
        store.mirror(str(project_id))
        return result

    @app.get("/api/projects/{project_id}/assets/fonts/{asset_id}")
    async def read_font(project_id: UUID, asset_id: UUID):
        with store.session() as session:
            get_project(session, str(project_id))
        return Response(fonts.get(str(project_id), str(asset_id)), media_type="font/woff2")

    @app.post("/api/projects/{project_id}/generate", status_code=202)
    async def generate(project_id: UUID):
        run_id = app.state.pipeline.start(str(project_id))
        with store.session() as session:
            return run_data(session.get(Run, run_id))

    @app.get("/api/projects/{project_id}/runs")
    async def runs(project_id: UUID):
        with store.session() as session:
            get_project(session, str(project_id))
            return [run_data(run) for run in session.scalars(select(Run).where(Run.project_id == str(project_id)).order_by(Run.created_at.desc()))]

    @app.get('/api/runs/{run_id}/plan')
    async def generation_plan(run_id: UUID):
        with store.session() as session:
            run = session.get(Run, str(run_id))
            if run is None: raise KeyError('Run not found')
            get_project(session, run.project_id)
            calls = run.artifacts.get('metrics', [])
            totals = {key: sum(c[key] for c in calls if c.get(key) is not None) if any(c.get(key) is not None for c in calls) else None
                      for key in ('prompt_tokens', 'completion_tokens', 'cached_prompt_tokens', 'total_tokens', 'latency_seconds')}
            return {'plan': run.artifacts.get('plan'), 'provider': run.provider,
                    'metrics': {'calls': calls, 'totals': totals, 'retry_count': sum(bool(c.get('retry')) for c in calls)},
                    'source_batches': run.artifacts.get('source_material', {}).get('batches', [])}

    @app.get('/api/runs/{run_id}/visual')
    async def visual_report(run_id: UUID):
        with store.session() as session:
            run = session.get(Run, str(run_id))
            if run is None: raise KeyError('Run not found')
            get_project(session, run.project_id)
            return {'provider': run.provider, 'scenes': run.artifacts.get('visual', run.artifacts.get('visual_partial', [])),
                    'qa': run.artifacts.get('qa'), 'composition_version': run.artifacts.get('composition_version'),
                    'compositions': run.artifacts.get('composition', run.artifacts.get('composition_partial', [])),
                    'composition_report': run.artifacts.get('composition_report', []),
                    'typography_version': run.artifacts.get('typography_version'), 'typography_fonts': run.artifacts.get('typography_fonts'),
                    'art_direction_version':run.artifacts.get('art_direction_version'),'art_direction_profile':run.artifacts.get('art_direction_profile'),'art_slide_profiles':run.artifacts.get('art_slide_profiles'),
                    'composition_failure': run.artifacts.get('composition_failure'),
                    'deck_director_version':run.artifacts.get('deck_director_version'),
                    'deck_visual_plan':run.artifacts.get('deck_visual'),
                    'deck_quality_report':run.artifacts.get('deck_quality_report'),
                    'asset_plan':run.artifacts.get('asset_plan'),
                    'asset_assignment_warnings':run.artifacts.get('asset_assignment_warnings',[]),'canonical_image_bindings':run.artifacts.get('canonical_image_bindings',[]),
                    'project_revision':session.get(Project,run.project_id).revision,
                    'asset_quality_report':run.artifacts.get('asset_quality_report'),
                    'asset_performance':run.artifacts.get('asset_performance'),
                    'asset_jobs':[image_task_data(row) for row in session.scalars(select(ImageTask).where(ImageTask.project_id==run.project_id,ImageTask.input['parent_run_id'].as_string()==run.id))] if run.artifacts.get('visual_assets_version') else [],
                    'deck_visual_telemetry':run.artifacts.get('deck_visual_telemetry'),
                    'experimental_design_report':run.artifacts.get('experimental_design_report')}

    @app.get('/api/runs/{run_id}/source/{chunk_id}')
    async def generation_source(run_id: UUID, chunk_id: str):
        from app.materials import SourceMaterial
        with store.session() as session:
            run = session.get(Run, str(run_id))
            if run is None: raise KeyError('Run not found')
            get_project(session, run.project_id)
            chunk = next((c for c in run.artifacts.get('plan', {}).get('source', []) if c['id'] == chunk_id), None)
            if chunk is None: raise KeyError('Source fragment not found')
            brief = Brief.model_validate(run.input)
            text = SourceMaterial(brief).text or brief.topic
            return {**chunk, 'text': text[chunk['start']:chunk['end']]}

    @app.post("/api/runs/{run_id}/cancel")
    async def cancel(run_id: UUID):
        await app.state.pipeline.cancel(str(run_id))
        return {"status": "cancelled"}

    @app.post("/api/runs/{run_id}/resume", status_code=202)
    async def resume(run_id: UUID):
        app.state.pipeline.resume(str(run_id))
        return {"status": "queued"}

    @app.get("/api/runs/{run_id}/events")
    async def events(run_id: UUID, request: Request):
        with store.session() as session:
            if session.get(Run, str(run_id)) is None:
                raise KeyError("Run not found")

        async def stream():
            sequence = None
            heartbeat = 0
            while not await request.is_disconnected():
                with store.session() as session:
                    run = run_data(session.get(Run, str(run_id)))
                if run["sequence"] != sequence:
                    sequence = run["sequence"]
                    yield f"id: {sequence}\nevent: progress\ndata: {json.dumps(run, ensure_ascii=False)}\n\n"
                if run["status"] not in ACTIVE:
                    return
                heartbeat += 1
                if heartbeat % 40 == 0:
                    yield ": heartbeat\n\n"
                await asyncio.sleep(0.25)

        return StreamingResponse(stream(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache"})

    @app.get("/api/projects/{project_id}/preview", response_class=HTMLResponse)
    async def preview(project_id: UUID):
        deck, _ = get_deck(project_id)
        return HTMLResponse(render_html(deck, assets.loader(str(project_id)), fonts.loader(str(project_id))), headers={"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"})

    @app.get("/api/projects/{project_id}/export/{format}")
    async def export(project_id: UUID, format: str):
        deck, revision = get_deck(project_id)
        if format == "json":
            content, media = deck.model_dump_json(indent=2).encode(), "application/json"
        elif format == "html":
            content, media = render_html(deck, assets.loader(str(project_id)), fonts.loader(str(project_id))).encode(), "text/html; charset=utf-8"
        elif format == "pdf":
            if not app.state.browser_available:
                raise HTTPException(503, "Chromium is missing. Run: python scripts/install-browser.py")
            try:
                content = await asyncio.to_thread(export_pdf, deck, assets.loader(str(project_id)), fonts.loader(str(project_id)))
                media = "application/pdf"
            except Exception:
                log.exception("pdf_export_failed project=%s", project_id)
                raise HTTPException(503, "Chromium could not render PDF. Check installation and backend logs")
        else:
            raise HTTPException(404, "Supported exports: html, json, pdf")
        filename = f"presentation-{project_id}-r{revision}.{format}"
        with store.session() as session:
            get_project(session, str(project_id))
        atomic_write(store.project_dir(str(project_id)) / "output" / filename, content)
        return Response(content, media_type=media, headers={"Content-Disposition": f'attachment; filename="{filename}"'})

    @app.get("/api/projects/{project_id}/slides/{slide_id}/preview.png")
    async def png(project_id: UUID, slide_id: UUID, dpi:int|None=Query(default=None,ge=72,le=300)):
        deck, _ = get_deck(project_id)
        if not app.state.browser_available:
            raise HTTPException(503, "Chromium is not installed")
        index = next((i for i, slide in enumerate(deck.slides) if slide.id == slide_id), None)
        if index is None:
            raise KeyError("Slide not found")
        from app.canvas import CanvasContext
        density=dpi if dpi is not None else 96 if deck.canvas else None
        try:CanvasContext.from_presentation(deck).raster(density)
        except ValueError as error:raise HTTPException(422,str(error))
        content = await asyncio.to_thread(export_png, deck, index, assets.loader(str(project_id)), fonts.loader(str(project_id)),**({'dpi':density} if density is not None else {}))
        with store.session() as session:
            get_project(session, str(project_id))
        return Response(content, media_type="image/png")

    @app.get("/api/projects/{project_id}/layout-check")
    async def layout_check(project_id: UUID):
        deck, _ = get_deck(project_id)
        if not app.state.browser_available:
            raise HTTPException(503, "Chromium is not installed")
        return {"issues": await asyncio.to_thread(inspect_layout, deck, assets.loader(str(project_id)), fonts.loader(str(project_id))), "checks": ["text_overflow"], "vision_qa": False}

    return app


def configure_logging():
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)


configure_logging()
app = create_app()
