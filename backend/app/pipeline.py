from __future__ import annotations

import asyncio
import hashlib
import logging
import time

import httpx
from app.canvas import CanvasContext

from sqlalchemy import select

from app.core import Settings, atomic_write
from app.db import ImageTask, Project, Run, Store, now
from app.presentation import compose
from app.providers.text import ProviderRegistry
from app.renderers.engine import render_html
from app.resources import ResourceManager
from app.schemas import AppliedTemplate, Brief, DesignPlan, Outline, Presentation, StyleProfile, Storyboard
from app.style_profiles import apply_profile, guidance
from app.templates import compose_template
from app.assets import AssetStore
from app.fonts import FontStore
from app.providers.requests import check_design, check_outline
from app.providers.requests import outline_messages
from app.materials import SourceMaterial, context_settings, input_tokens
from app.planning import Planner, needs_plan, planned_outline_messages, source_chunks
from app.providers import metrics

log = logging.getLogger(__name__)
ACTIVE = ("queued", "running", "awaiting_selection")
STAGES = ("outline", "compose", "render")
BATCH_SIZE = 6


class Conflict(ValueError):
    pass


class Pipeline:
    def __init__(self, store: Store, settings: Settings):
        self.store = store
        self.settings = settings
        self.registry = ProviderRegistry(settings)
        self.resources = ResourceManager()
        self.tasks: dict[str, asyncio.Task] = {}
        self.closing = False

    def active_run(self, session, project_id: str):
        return session.scalar(select(Run).where(Run.project_id == project_id, Run.status.in_(ACTIVE))) or session.scalar(select(ImageTask).where(ImageTask.project_id == project_id, (ImageTask.status.in_(ACTIVE) | (ImageTask.artifacts['remote_unconfirmed'].as_boolean() == True))))

    def start(self, project_id: str, workflow='legacy', revision=None, design=None) -> str:
        with self.store.session.begin() as session:
            project = session.get(Project, project_id)
            if project is None or project.deleted_at:
                raise KeyError("Project not found")
            if self.active_run(session, project_id):
                raise Conflict("Generation is already active")
            if revision is not None and project.revision != revision:
                raise Conflict('Project changed. Reload before generating')
            storyboard = Storyboard.model_validate(project.storyboard) if project.storyboard else None
            if workflow == 'design':
                if not storyboard or storyboard.status not in ('approved', 'designed'):
                    raise Conflict('Сначала проверьте и подтвердите текст слайдов')
                from app.templates import TemplateStore
                selected = Brief.model_validate({**project.brief, **design.model_dump(mode='json')})
                if not selected.canvas and selected.composition_engine == 'v2' and not selected.semantic_design:
                    raise Conflict('Composition v2 requires semantic design')
                if not selected.canvas and selected.typography_engine == 'v2' and (not selected.semantic_design or selected.composition_engine!='v2'):
                    raise Conflict('Adaptive typography requires Composition Engine v2 and semantic design')
                if not selected.canvas and selected.art_direction_engine=='v1' and selected.typography_engine!='v2':raise Conflict('Art direction requires adaptive typography')
                if selected.deck_director=='v1' and selected.art_direction_engine!='v1':raise Conflict('Deck visual planning requires art direction v1')
                if not selected.canvas and selected.experimental_design=='kimi-editorial-v1' and (selected.composition_engine!='v2' or selected.typography_engine!='v2' or selected.art_direction_engine!='v1'):
                    raise Conflict('Kimi editorial design requires Composition v2, Adaptive Typography v2 and Art Direction v1')
                if selected.asset_settings.engine in ('v1','v2') and selected.deck_director!='v1':raise Conflict('Visual asset orchestration requires Deck Visual Director v1')
                if any(i<1 or i>len(storyboard.outline.slides) for i in selected.director_locks):raise Conflict('Visual lock refers to an absent slide')
                if selected.director_locks and selected.deck_director!='v1':raise Conflict('Enable deck visual planning to use family locks')
                if any(i<1 or i>len(storyboard.outline.slides) for i in selected.slide_image_policies):raise Conflict('Номер слайда в настройках изображений отсутствует')
                if selected.vision_review and (not selected.semantic_design or self.settings.provider == 'ollama'):
                    raise Conflict('Визуальная проверка требует смыслового дизайна и LM Studio с vision-моделью (или явного MOCK)')
                if selected.semantic_design and selected.layout_choices:
                    raise Conflict('В смысловом дизайне композицию выбирает модель; сбросьте ручные макеты')
                project.brief = TemplateStore(self.store).attach(session, project, selected).model_dump(mode='json')
                if selected.style == 'template':
                    from app.themes import selected_spec, all_layouts
                    selected_template = AppliedTemplate.model_validate(project.template_snapshot)
                    selected_spec(selected_template.spec, selected)
                    if any(position < 1 or position > len(storyboard.outline.slides) or name not in all_layouts(selected_template.spec) for position, name in selected.layout_choices.items()):
                        raise Conflict('Выбранный макет отсутствует или указан неверный номер слайда')
                project.revision += 1; project.updated_at = now()
            resolved_brief=Brief.model_validate(project.brief)
            if resolved_brief.canvas and workflow!='text':
                if project.style_profile and project.style_profile.get('enabled',True):
                    raise Conflict('Reference style adaptation is not enabled for canvas-base.v1; disable the profile before page composition')
                if resolved_brief.style not in ('editorial','midnight','botanical'):
                    raise Conflict('Canvas page design currently supports the three native palettes, not legacy template or free-design geometry')
                if resolved_brief.deck_director!='legacy' or resolved_brief.asset_settings.engine!='legacy':
                    raise Conflict('Global visual/image orchestration is not enabled for canvas-base.v1; existing assets remain editable')
                if resolved_brief.vision_review:raise Conflict('Canvas page vision repair/review is not part of this geometry policy')
            run = Run(project_id=project_id, input=project.brief, provider=self.settings.provider, model=self.settings.selected_model)
            run.artifacts = {'workflow': workflow} if workflow != 'legacy' else {}
            if workflow != 'design' and needs_plan(Brief.model_validate(project.brief)):
                run.artifacts = {**run.artifacts, 'planning_version': 1, 'context_tokens': context_settings(self.settings, self.settings.provider, Brief.model_validate(project.brief))[0]}
                run.stage = 'plan'
            if workflow == 'design':
                run.stage = 'design' if project.brief['style'] == 'custom' else 'compose'
                if project.brief.get('semantic_design'):
                    run.artifacts = {**run.artifacts, 'visual_version': 3}
                    if project.brief.get('composition_engine') == 'v2':
                        run.artifacts['composition_version'] = '2.0'
                        if project.brief.get('typography_engine')=='v2':
                            from app.typography_policy import policy
                            run.artifacts.update(composition_version='2.1',typography_version='2.0',typography_policy=policy(project.brief.get('typography_profile','educational')).model_dump(mode='json'))
                            from app.composition_checkpoints import run_contract
                            run.artifacts['shared_composition_contract']=run_contract()
                    if project.brief.get('art_direction_engine')=='v1':run.artifacts.update(composition_version='2.2',art_direction_version='1.0')
                    if project.brief.get('deck_director')=='v1':run.artifacts['deck_director_version']='1.0'
                    if project.brief.get('experimental_design')=='kimi-editorial-v1':
                        from app.experimental_layout import VERSION
                        run.artifacts['experimental_design_version']=VERSION
                    if project.brief.get('asset_settings',{}).get('engine')=='v1':run.artifacts['visual_assets_version']='1.0'
                    if project.brief.get('asset_settings',{}).get('engine')=='v2':run.artifacts['visual_assets_version']='2.0'
                    if project.brief['style'] != 'custom': run.stage = 'visual'
                run.artifacts = {**run.artifacts, 'outline': storyboard.outline.model_dump(mode='json'), 'storyboard': storyboard.model_dump(mode='json'),
                                 'content_provider': 'mock' if 'mock' in storyboard.rewritten.values() else storyboard.provider,
                                 'content_model': storyboard.model}
                source_run = session.get(Run, str(storyboard.source_run_id)) if storyboard.source_run_id else None
                if project.brief.get('deck_director')=='v1':
                    from app.director_media import freeze
                    try:protected=freeze(project.presentation,len(storyboard.outline.slides))
                    except ValueError as error:raise Conflict(str(error)) from error
                    if protected:run.artifacts={**run.artifacts,'director_protected_media':protected}
                if source_run and source_run.project_id == project_id:
                    for key in ('plan', 'source_material'):
                        if key in source_run.artifacts: run.artifacts[key] = source_run.artifacts[key]
            if resolved_brief.canvas and workflow!='text':
                from app.page_composition import page_policy,PAGE_VERSION
                from app.composition_checkpoints import run_contract
                canvas=CanvasContext.resolve(resolved_brief.canvas)
                run.artifacts.update(canvas_geometry_version='canvas-geometry.v1',canvas_sha256=canvas.sha256,
                    canvas_policy_version=PAGE_VERSION,typography_policy=page_policy(canvas,resolved_brief.typography_profile).model_dump(mode='json'),
                    shared_composition_contract=run_contract())
                if resolved_brief.experimental_design=='kimi-editorial-v1':run.artifacts['experimental_design_version']='canvas-editorial.v1'
                if resolved_brief.experimental_design=='kimi-rich-v1':run.artifacts['experimental_design_version']='canvas-rich.v1'
            if workflow != 'text' and project.style_profile and project.style_profile.get('enabled', True):
                run.artifacts = {**(run.artifacts or {}), 'style_profile': StyleProfile.model_validate(project.style_profile).model_dump(mode='json')}
            if workflow != 'text' and project.brief.get("style") == "template":
                if project.template_snapshot is None:
                    raise Conflict("Choose a saved template before generation")
                applied=AppliedTemplate.model_validate(project.template_snapshot)
                run.artifacts = {**(run.artifacts or {}), "template": applied.model_dump(mode="json")}
                if applied.spec.professional:
                    from app.adaptive_pipeline import implementation
                    from app.composition_checkpoints import run_contract
                    if workflow!='design' or project.presentation:
                        raise Conflict('Professional доступен при первом оформлении утверждённого текста')
                    if (run.artifacts.get('style_profile') or resolved_brief.layout_choices or resolved_brief.template_tint
                            or any(getattr(resolved_brief,k)!='legacy' for k in ('composition_engine','typography_engine',
                                'art_direction_engine','experimental_design','deck_director'))):
                        raise Conflict('Professional требует собственных рецептов без стороннего профиля и ручных макетов')
                    run.artifacts.pop('visual_version',None)
                    run.artifacts.update(professional_version=applied.spec.professional.version,professional_sha=implementation(),
                                         shared_composition_contract=run_contract())
                    run.stage='compose'
            session.add(run)
            session.flush()
            run_id = run.id
        self.store.mirror(project_id)
        self.launch(run_id)
        return run_id

    def launch(self, run_id):
        task = asyncio.create_task(self.execute(run_id), name=f"pipeline-{run_id}")
        self.tasks[run_id] = task

        def done(completed):
            self.tasks.pop(run_id, None)
            if not completed.cancelled() and completed.exception():
                log.error("Pipeline task failed outside stage handling: %s", completed.exception())
        task.add_done_callback(done)

    def update(self, run_id, **changes):
        with self.store.session.begin() as session:
            run = session.get(Run, run_id)
            for key, value in changes.items():
                setattr(run, key, value)
            run.sequence += 1
            run.updated_at = now()
            project_id = run.project_id
        self.store.mirror(project_id)

    async def execute(self, run_id):
        interval_start=time.perf_counter()
        metric_token = stage_token = None
        stage = 'plan'
        try:
            with self.store.session() as session:
                run = session.get(Run, run_id)
                project_id, brief = run.project_id, Brief.model_validate(run.input)
                artifacts, provider_name, model = dict(run.artifacts), run.provider, run.model
                run_created_at=run.created_at
            measurement_session=None
            if artifacts.get('shared_composition_contract'):
                from app.composition_checkpoints import verify_run
                from app.composition_measurement import MeasurementSession
                verify_run(artifacts['shared_composition_contract'])
                measurement_session=MeasurementSession()
            if artifacts.get('canvas_geometry_version'):
                if artifacts['canvas_sha256']!=CanvasContext.resolve(brief.canvas).sha256:
                    raise ValueError('Canvas checkpoint geometry changed; partial results cannot be reused')
            profile = StyleProfile.model_validate(artifacts['style_profile']) if artifacts.get('style_profile') else None
            workflow = artifacts.get('workflow', 'legacy')
            if workflow == 'text': brief = brief.model_copy(update={'include_images': True})
            def checkpoint():
                self.update(run_id, artifacts=dict(artifacts))
            if artifacts.get('visual_assets_version') and brief.asset_settings.mode!='manual':
                frozen=artifacts.get('asset_preflight')
                if artifacts['visual_assets_version']=='2.0':
                    from app.asset_engine_v2 import preflight
                    artifacts['asset_preflight']=await preflight(self.images,brief.asset_settings,frozen);checkpoint()
                    frozen=artifacts['asset_preflight']
                if frozen and frozen['provider']!=self.images.provider.name:raise ValueError('Restore the original image provider before resuming visual asset orchestration')
                if not frozen:
                    caps=await self.images.status()
                    if not caps['connected'] or not caps['workflows']:raise ValueError(caps.get('error') or 'Local image workflow unavailable; no LLM planning started')
                    if brief.asset_settings.checkpoint not in caps['checkpoints']:raise ValueError('Selected installed image checkpoint unavailable; no LLM planning started')
                    artifacts['asset_preflight']=dict(provider=caps['provider'],checkpoint=brief.asset_settings.checkpoint,workflows=caps['workflows'],gpu=caps.get('gpu'),mock=caps['mock'])
                    checkpoint()
            def ensure_design_profiles():
                from app.design_system import profile_from_deck,DesignProfile
                if 'design_profile' not in artifacts:
                    base_brief=brief.model_copy(update={'include_images':False})
                    base=compose_template(project_id,base_brief,Outline.model_validate(artifacts['outline']),provider_name,model,AppliedTemplate.model_validate(artifacts['template'])) if brief.style=='template' else compose(project_id,base_brief,Outline.model_validate(artifacts['outline']),provider_name,model,DesignPlan.model_validate(artifacts['design']) if 'design' in artifacts else None)
                    if profile:base=apply_profile(base,profile)
                    if artifacts.get('deck_director_version'):
                        from app.director_media import template_media
                        protected=template_media(base,artifacts.get('director_protected_media'))
                        if protected:artifacts['director_protected_media']=protected
                    artifacts['design_profile']=profile_from_deck(base,brief).model_dump(mode='json');checkpoint()
                if artifacts.get('art_direction_version') and 'art_direction_profile' not in artifacts:
                    from app.art_direction import build,at_slide
                    direction=build(brief.art_direction_style,DesignProfile.model_validate(artifacts['design_profile']),profile)
                    artifacts['art_direction_profile']=direction.model_dump(mode='json')
                    artifacts['art_slide_profiles']=[at_slide(direction,profile,i+1).model_dump(mode='json') for i in range(len(artifacts['outline']['slides']))];checkpoint()
            def on_metric(item):
                artifacts.setdefault('metrics', []).append(item)
                checkpoint()
            metric_token = metrics.sink.set(on_metric)
            material = SourceMaterial(brief)
            requested_context = brief.context_tokens or artifacts.get('context_tokens') or artifacts.get("source_material", {}).get("context_tokens")
            provider = self.registry.get(provider_name, requested_context)
            context_length, output_tokens = context_settings(self.settings, provider_name, brief)
            if requested_context: context_length = requested_context
            if material.text and "source_material" not in artifacts:
                artifacts["source_material"] = {**material.metadata(), "context_tokens": context_length}
            # Resume must retain the exact configured model, not silently switch it.
            if provider_name == "ollama" and model != self.settings.ollama_model:
                raise ValueError("Restore the original LPS_OLLAMA_MODEL before resuming this run")
            if provider_name == "lmstudio" and model != self.settings.lmstudio_model:
                raise ValueError("Restore the original LPS_LMSTUDIO_MODEL before resuming this run")
            self.update(run_id, status="running", error=None)
            stages = ("outline", "design", "compose", "render") if brief.style == "custom" else STAGES
            if workflow == 'text': stages = ('outline',)
            if workflow == 'design': stages = ('design', 'compose', 'render') if brief.style == 'custom' else ('compose', 'render')
            if workflow == 'design' and artifacts.get('visual_version') in (1, 2, 3):
                stages = (('design',) if brief.style == 'custom' else ()) + ('visual', 'compose', 'qa', 'render')
                if artifacts.get('composition_version') in ('2.0','2.1','2.2'):
                    stages = (('design',) if brief.style == 'custom' else ()) + ('visual', 'composition', 'compose', 'qa', 'render')
                if artifacts.get('deck_director_version'):
                    stages=tuple(s for stage_name in stages for s in (('deck_visual',stage_name) if stage_name=='visual' else (stage_name,)))
                if artifacts.get('visual_assets_version'):
                    stages=tuple(s for name in stages for s in ((name,'asset_plan','assets','media_compose') if name=='compose' else (name,)))
                if artifacts.get('experimental_design_version'):
                    stages=tuple(s for name in stages for s in (('experimental_design',name) if name=='qa' else (name,)))
            if artifacts.get('canvas_geometry_version'):
                stages=(('outline',) if workflow!='design' else ())+(('visual',) if artifacts.get('visual_version') else ())+('compose',)
                if artifacts.get('experimental_design_version'):stages+=('experimental_design',)
                stages+=('qa','render')
            if artifacts.get('professional_version'):
                stages=('compose','qa','render')
            if workflow != 'design' and artifacts.get('planning_version'): stages = ('plan', *stages)
            for stage_index, stage in enumerate(stages):
                await asyncio.sleep(0)
                if stage in artifacts:
                    continue
                self.update(run_id, stage=stage, progress=int(stage_index / len(stages) * 100))
                if stage_token is not None: metrics.stage.reset(stage_token)
                stage_token = metrics.stage.set(stage)
                with self.store.session() as session:
                    attempts = dict(session.get(Run, run_id).attempts)
                attempts[stage] = attempts.get(stage, 0) + 1
                self.update(run_id, attempts=attempts)
                if stage == 'plan':
                    def plan_checkpoint():
                        partial = artifacts.get('planning_partial', {})
                        fraction = .6 * partial.get('analyzed', 0) / max(1, len(partial.get('source', [])))
                        fraction += .4 * len(partial.get('slides', [])) / max(1, partial.get('count', brief.slide_count))
                        self.update(run_id, artifacts=dict(artifacts), progress=min(int(100 / len(stages)) - 1, int(fraction * 100 / len(stages))))
                    async with self.resources.lease(provider,run_id if artifacts.get('visual_assets_version') else None):
                        planner = Planner(provider, brief, artifacts, plan_checkpoint, context_length, output_tokens, self.settings.inference_timeout)
                        artifact = await planner.run()
                    artifacts.pop('planning_partial', None)
                elif stage == "outline":
                    plan = artifacts.get('plan')
                    total = plan['slide_count'] if plan else brief.slide_count
                    chunks = source_chunks(brief) if plan else []
                    saved = artifacts.get("outline_partial", {}).get("slides", [])
                    completed = Outline.model_validate({"slides": saved}).slides if saved else []
                    if len(completed) > total:
                        raise ValueError("Invalid outline checkpoint length")
                    async with self.resources.lease(provider,run_id if artifacts.get('visual_assets_version') else None):
                        while len(completed) < total:
                            offset = len(completed)
                            batch = brief.model_copy(update={"slide_count": min(artifacts.get("outline_batch_limit", BATCH_SIZE), total - offset)})
                            planned = None
                            if plan:
                                for count in range(min(batch.slide_count, 3 if brief.include_images else 4), 0, -1):
                                    batch = brief.model_copy(update={'slide_count': count})
                                    planned = planned_outline_messages(brief, plan, chunks, offset, count, completed, context_length, output_tokens, allow_summary=count == 1, style_context=guidance(profile, offset, count))
                                    if input_tokens(planned) + min(output_tokens, context_length - 1024) <= context_length: break
                                else: raise ValueError('План слайда не помещается в контекст; увеличьте окно. Исходник и план сохранены')
                            elif material.text:
                                # Keep every source character, reducing the output range
                                # rather than truncating a lecture to fit its context.
                                source_batch_max = min(batch.slide_count, 3 if brief.include_images else 4)
                                for count in range(source_batch_max, 0, -1):
                                    batch = brief.model_copy(update={"slide_count": count})
                                    planned = outline_messages(batch, offset, brief.slide_count, [s.title for s in completed[-6:]], context_length, output_tokens)
                                    if input_tokens(planned) + min(output_tokens, context_length - 1024) <= context_length: break
                                else:
                                    raise ValueError("Материал одного слайда не помещается в выбранный контекст. Увеличьте окно в задании или число слайдов; исходный текст сохранён полностью")
                            if profile and not plan:
                                import json
                                if planned is None: planned = outline_messages(batch, offset, total, [s.title for s in completed[-6:]], context_length, output_tokens)
                                payload = json.loads(planned[1]['content']); payload['reference_style'] = guidance(profile, offset, batch.slide_count)
                                planned[1]['content'] = json.dumps(payload, ensure_ascii=False)
                                if input_tokens(planned) + min(output_tokens, context_length - 1024) > context_length:
                                    if batch.slide_count > 1:
                                        artifacts['outline_batch_limit'] = max(1, batch.slide_count // 2); self.update(run_id, artifacts=dict(artifacts)); continue
                                    raise ValueError('Материал вместе с профилем стиля не помещается в контекст; увеличьте окно')
                            try:
                                async with asyncio.timeout(self.settings.inference_timeout):
                                    if plan or profile:
                                        result = await provider.planned_outline(batch, planned)
                                    else:
                                        result = await provider.outline(batch, offset=offset, total=total, previous_titles=[s.title for s in completed[-6:]]) if total > BATCH_SIZE or material.text else await provider.outline(batch)
                            except (TimeoutError, httpx.TimeoutException) as error:
                                if batch.slide_count > 1:
                                    # Strictly decrease the batch size: at most 6→3→1.
                                    # Keep the same source/output offset until success.
                                    artifacts["outline_batch_limit"] = max(1, batch.slide_count // 2)
                                    self.update(run_id, artifacts=dict(artifacts))
                                    log.warning("outline_timeout_reducing_batch run=%s offset=%s count=%s next=%s", run_id, offset, batch.slide_count, artifacts["outline_batch_limit"])
                                    continue
                                raise TimeoutError(f"Модель {provider_name} не ответила за {self.settings.inference_timeout:g} с при подготовке слайда {offset + 1}. "
                                                   f"Сохранено слайдов: {len(completed)} из {total}. "
                                                   "Нажмите «Продолжить», чтобы повторить этот слайд; исходный текст сохранён полностью") from error
                            result = Outline.model_validate(result); check_outline(batch, result)
                            if plan:
                                for index, item in enumerate(result.slides):
                                    item.title = plan['slides'][offset + index]['title']
                            elif material.aligned:
                                for index, item in enumerate(result.slides):
                                    item.title = material.headings[offset + index][2].strip()[:120] or item.title
                            completed.extend(result.slides)
                            if planned is not None and (plan or material.text):
                                import json
                                sent = json.loads(planned[1]["content"])
                                artifacts.setdefault('source_material', {**material.metadata(), 'context_tokens': context_length})
                                record = {'slide_offset': offset, 'slide_count': batch.slide_count, 'mode': sent['source_mode'], 'estimated_input_tokens': input_tokens(planned)}
                                if plan:
                                    record['source_ids'] = sorted({sid for s in plan['slides'][offset:offset + batch.slide_count] for sid in s['source_ids']})
                                    record['raw_source_characters'] = sum(len(c['text']) for c in sent['source_chunks'])
                                else:
                                    record.update(source_range=sent['source_range'], focus_range=sent.get('source_focus_range', sent['source_range']))
                                artifacts['source_material']['batches'].append(record)
                            artifacts["outline_partial"] = {"slides": [s.model_dump(mode="json") for s in completed]}
                            self.update(run_id, artifacts=dict(artifacts), progress=int((stage_index + len(completed) / total) * (100 / len(stages))))
                    result = Outline(slides=completed)
                    artifacts.pop("outline_partial", None)
                    artifact = result.model_dump(mode="json")
                elif stage == "design":
                    async with self.resources.lease(provider,run_id if artifacts.get('visual_assets_version') else None):
                        async with asyncio.timeout(self.settings.inference_timeout):
                            result = DesignPlan.model_validate(await provider.design(brief, Outline.model_validate(artifacts["outline"]), style_context=guidance(profile)) if profile else await provider.design(brief, Outline.model_validate(artifacts["outline"])))
                            check_design(brief, result)
                    artifact = result.model_dump(mode="json")
                elif stage == 'deck_visual':
                    from app.deck_director import plan as deck_plan
                    from app.design_system import DesignProfile
                    ensure_design_profiles()
                    if artifacts.get('visual_assets_version') and provider_name!='mock':artifacts['ram_preflight']=self.resources.preflight()
                    async with self.resources.lease(provider,run_id if artifacts.get('visual_assets_version') else None):
                        artifact=await deck_plan(provider,Outline.model_validate(artifacts['outline']),brief,
                            DesignProfile.model_validate(artifacts['design_profile']),artifacts['art_direction_profile'],profile,
                            artifacts,checkpoint,context_length,output_tokens,self.settings.inference_timeout,protected_media=artifacts.get('director_protected_media'))
                    artifacts.pop('deck_visual_partial',None)
                elif stage == 'visual':
                    from app.visual import plan_scenes
                    def save_visual(values):
                        artifacts['visual_partial'] = values
                        self.update(run_id, artifacts=dict(artifacts), progress=int((stage_index + len(values) / len(artifacts['outline']['slides'])) * 100 / len(stages)))
                    if artifacts.get('visual_version')==3:
                        from app.design_system import profile_from_deck,DesignProfile
                        ensure_design_profiles()
                        from app.visual_design import plan
                        async with self.resources.lease(provider,run_id if artifacts.get('visual_assets_version') else None):
                            artifact=await plan(provider,Outline.model_validate(artifacts['outline']),brief,artifacts.get('visual_partial',[]),save_visual,context_length,output_tokens,self.settings.inference_timeout,DesignProfile.model_validate(artifacts['design_profile']),art_context=artifacts.get('art_slide_profiles'),deck_context=artifacts.get('deck_visual'),protected_media=artifacts.get('director_protected_media'))
                    else:
                      async with self.resources.lease(provider,run_id if artifacts.get('visual_assets_version') else None):
                        artifact = await plan_scenes(provider, Outline.model_validate(artifacts['outline']), brief,
                            artifacts.get('visual_partial', []), save_visual, context_length, output_tokens,
                            self.settings.inference_timeout, profile, photo_frames=artifacts.get('visual_version')==2)
                    artifacts.pop('visual_partial', None)
                elif stage == 'composition':
                    from app.composition import plan as plan_composition
                    from app.design_system import DesignProfile
                    def save_composition(values):
                        artifacts['composition_partial'] = values
                        self.update(run_id, artifacts=dict(artifacts), progress=int((stage_index+len(values)/len(artifacts['outline']['slides']))*100/len(stages)))
                    async with self.resources.lease(provider,run_id if artifacts.get('visual_assets_version') else None):
                        from app.schemas import CompositionSpec,AdaptiveCompositionSpec,ArtisticCompositionSpec
                        artifact = await plan_composition(provider, Outline.model_validate(artifacts['outline']), artifacts['visual'], brief,
                            DesignProfile.model_validate(artifacts['design_profile']), artifacts.get('composition_partial', []), save_composition,
                            context_length, output_tokens, self.settings.inference_timeout,
                            spec_type=ArtisticCompositionSpec if artifacts.get('art_direction_version') else AdaptiveCompositionSpec if artifacts.get('typography_version') else CompositionSpec,typography_context=artifacts.get('typography_policy'),art_context=artifacts.get('art_slide_profiles'),deck_context=artifacts.get('deck_visual'))
                    artifacts.pop('composition_partial', None)
                elif stage=='compose' and artifacts.get('professional_version'):
                    from app.adaptive_pipeline import compose_professional
                    def professional_progress(done,total):
                        self.update(run_id,artifacts=dict(artifacts),progress=int((stage_index+done/total)*100/len(stages)))
                    deck=await compose_professional(self.store,project_id,brief,artifacts,self.resources,provider,run_id,
                        run_created_at,self.settings.inference_timeout,checkpoint,professional_progress)
                    artifact=deck.model_dump(mode='json')
                elif stage == 'compose' and artifacts.get('canvas_geometry_version'):
                    from app.page_pipeline import compose_pages
                    outline=Outline.model_validate(artifacts['outline'])
                    def page_progress(done,total):
                        self.update(run_id,artifacts=dict(artifacts),progress=int((stage_index+done/total)*100/len(stages)))
                    deck=await compose_pages(self.store,project_id,brief,outline,artifacts.get('content_provider',provider_name),
                        artifacts.get('content_model',model),run_created_at,artifacts,measurement_session,checkpoint,page_progress)
                    from app.design_system import profile_from_deck
                    artifacts['design_profile']=profile_from_deck(deck,brief).model_dump(mode='json')
                    if workflow=='design':
                        deck.generation.update(content_run_id=str(artifacts['storyboard'].get('source_run_id') or ''),design_provider=provider_name,
                            design_run_id=run_id,storyboard_sha256=hashlib.sha256(outline.model_dump_json().encode()).hexdigest())
                    if artifacts.get('plan'):
                        deck.generation.update(plan_version='1.0',plan_run_id=run_id,slide_count_mode=brief.slide_count_mode,
                            source_sha256=artifacts['plan']['source_sha256'],context_tokens=str(context_length))
                    if material.text:deck.generation.update(source_sha256=artifacts['source_material']['sha256'],context_tokens=str(context_length))
                    artifact=deck.model_dump(mode='json')
                elif stage == "compose":
                    outline = Outline.model_validate(artifacts["outline"])
                    design = DesignPlan.model_validate(artifacts["design"]) if "design" in artifacts else None
                    content_provider = artifacts.get('content_provider', provider_name)
                    content_provider = content_provider if content_provider in ('mock', 'lmstudio', 'ollama') else provider_name
                    content_model = artifacts.get('content_model', model)
                    # Version 2 scenes own illustration placement and prompts. The
                    # base deck supplies only its theme; reviewed text may have no
                    # legacy image_prompt, including deliberately text-only slides.
                    base_brief = brief.model_copy(update={'include_images': False}) if artifacts.get('visual_version') in (2, 3) else brief
                    deck = compose_template(project_id, base_brief, outline, content_provider, content_model, AppliedTemplate.model_validate(artifacts["template"])) if brief.style == "template" else compose(project_id, base_brief, outline, content_provider, content_model, design)
                    if brief.style != 'template' and (brief.heading_font or brief.body_font or brief.typography_scale != 1):
                        from app.themes import enhance, restyle
                        from app.templates import _layout
                        from app.schemas import TemplateSpec
                        spec = enhance(TemplateSpec(theme=deck.theme, cover=_layout(deck.slides[0]), content=_layout(deck.slides[min(1, len(deck.slides)-1)]), closing=_layout(deck.slides[-1])))
                        deck = restyle(deck, spec, brief)
                    if artifacts.get('visual_version') in (1, 2, 3):
                        from app.visual import compose_scenes
                        if artifacts.get('visual_version')==3:
                            from app.visual_design import compose_base,compose_slide
                            from app.design_system import DesignProfile
                            design_profile=DesignProfile.model_validate(artifacts['design_profile'])
                            deck=compose_base(deck,outline,artifacts['visual'],brief,provider_name,model,design_profile)
                            if artifacts.get('director_protected_media'):
                                from app.director_media import retain
                                deck=retain(deck,artifacts['director_protected_media'])
                            if artifacts.get('deck_director_version'):
                                from app.deck_director import snapshot as snapshot_deck
                                snapshot_deck(deck,artifacts['deck_visual'],brief.director_locks)
                                deck.generation['deck_visual_input_sha256']=artifacts['deck_visual_telemetry']['input_sha256']
                            if artifacts.get('visual_assets_version'):deck.generation['visual_assets_version']=artifacts['visual_assets_version']
                            if artifacts.get('composition_version') in ('2.0','2.1','2.2'):
                                if profile:deck=apply_profile(deck,profile)
                                from app.composition import choose,input_hash
                                from app.composition_layouts import annotate
                                from app.schemas import CompositionSpec,Slide
                                if artifacts.get('typography_version')=='2.0':
                                    from app.schemas import AdaptiveCompositionSpec
                                    from app.typography_contracts import TypographyPolicy
                                    from app.typography_layout import assign_roles
                                    from app.typography_fonts import Registry
                                    from app.typography_engine import choose,checkpoint_hash
                                    typography_policy=TypographyPolicy.model_validate(artifacts['typography_policy'])
                                    if artifacts.get('art_direction_version'):
                                        from app.schemas import ArtisticCompositionSpec
                                        from app.art_engine import choose,checkpoint_hash
                                        from app.art_direction import snapshot
                                        from app.art_contracts import ArtDirectionProfile
                                        from app.visual_grammar import normalize_roles,attach_sources
                                        spec_type=ArtisticCompositionSpec
                                    else:spec_type=AdaptiveCompositionSpec
                                    for i,s in enumerate(deck.slides):
                                        source=annotate(s,artifacts['visual'][i]);sp=spec_type.model_validate(artifacts['composition'][i])
                                        if artifacts.get('deck_director_version'):
                                            from app.director_layout import prepare_spec
                                            sp,_=prepare_spec(deck,source,sp)
                                        if artifacts.get('art_direction_version'):source=attach_sources(source,artifacts['visual'][i],outline.slides[i])
                                        deck.slides[i]=assign_roles(source,sp,typography_policy)
                                        if artifacts.get('art_direction_version'):deck.slides[i]=normalize_roles(deck.slides[i],sp)
                                    artifacts['typography_fonts']=await asyncio.to_thread(Registry(self.store,project_id).bind,deck,typography_policy,brief,artifacts.get('typography_fonts'))
                                    checkpoint()
                                    if artifacts.get('art_direction_version'):
                                        from app.director_layout import context as director_context
                                        input_hash=lambda s,sp,dp:checkpoint_hash(s,sp,dp,typography_policy,ArtDirectionProfile.model_validate(artifacts['art_slide_profiles'][index]),director_context(deck) if artifacts.get('deck_director_version') else None)
                                    else:input_hash=lambda s,sp,dp:checkpoint_hash(s,sp,dp,typography_policy)
                                else:spec_type=CompositionSpec
                                saved=artifacts.setdefault('composition_layout_partial',[])
                                for index,slide in enumerate(deck.slides):
                                    if not artifacts.get('art_direction_version'):slide=annotate(slide,artifacts['visual'][index])
                                    else:snapshot(deck,ArtDirectionProfile.model_validate(artifacts['art_slide_profiles'][index]))
                                    # compose_base creates fresh IDs on resume. Reuse the
                                    # original native input snapshot before verifying its hash.
                                    if index < len(saved):
                                        entry=saved[index];slide=Slide.model_validate(entry['input'])
                                    spec=spec_type.model_validate(artifacts['composition'][index])
                                    contract=None
                                    if measurement_session is not None:
                                        from app.composition_checkpoints import identity,verify_identity
                                        contract=identity(deck,slide,policy=typography_policy,phase='classic',position=index,preferred=spec,design=design_profile,
                                            image_loader=AssetStore(self.store).loader(project_id),font_loader=FontStore(self.store).loader(project_id))
                                    if index<len(saved):
                                        if contract is not None:verify_identity(saved[index].get('shared_core_checkpoint'),contract)
                                        if saved[index]['report']['input_sha256'] != input_hash(saved[index]['input'],spec,design_profile):raise ValueError('Composition checkpoint input changed')
                                        deck.slides[index]=Slide.model_validate(saved[index]['slide']);continue
                                    try:
                                        kwargs={'measurement_session':measurement_session} if measurement_session is not None else {}
                                        from app.measured_composition import bounded_call
                                        call=bounded_call if measurement_session is not None else asyncio.to_thread
                                        result,report=await call(choose,deck,slide,spec,design_profile,AssetStore(self.store).loader(project_id),FontStore(self.store).loader(project_id),**kwargs)
                                    except ValueError as error:
                                        if hasattr(error,'report'):artifacts['composition_failure']=error.report;checkpoint()
                                        raise
                                    deck.slides[index]=result
                                    saved.append({'input':slide.model_dump(mode='json'),'slide':result.model_dump(mode='json'),'report':report,**({'shared_core_checkpoint':contract} if contract is not None else {})})
                                    self.update(run_id, artifacts=dict(artifacts), progress=int((stage_index+(index+1)/len(deck.slides))*100/len(stages)))
                                artifacts['composition_report']=[entry['report'] for entry in saved]
                                artifacts.pop('composition_layout_partial',None);artifacts.pop('composition_failure',None)
                                deck.generation['composition_version']=artifacts['composition_version']
                                if measurement_session is not None:deck.generation['shared_composition_core_version']=artifacts['shared_composition_contract']['engine_revision']
                                if artifacts.get('art_direction_version'):
                                    import json
                                    snapshot(deck,ArtDirectionProfile.model_validate(artifacts['art_direction_profile']))
                                    deck.generation['art_slide_profiles']=json.dumps({str(s.id):p for s,p in zip(deck.slides,artifacts['art_slide_profiles'])})
                                if artifacts.get('deck_director_version'):
                                    from app.deck_quality import report as deck_report
                                    artifacts['deck_quality_report']=deck_report(deck,artifacts['composition_report'])
                            else:
                                saved=artifacts.setdefault('hybrid_partial',[])
                                for index,slide in enumerate(deck.slides):
                                    if index<len(saved):deck.slides[index]=type(slide).model_validate(saved[index]);continue
                                    deck.slides[index]=await asyncio.to_thread(compose_slide,deck,slide,design_profile,FontStore(self.store).loader(project_id))
                                    saved.append(deck.slides[index].model_dump(mode='json'));checkpoint()
                                artifacts.pop('hybrid_partial',None)
                        else:
                            deck = compose_scenes(deck, outline, artifacts['visual'], brief, provider_name, model, photo_frames=artifacts.get('visual_version')==2)
                        deck.generation['visual_run_id'] = run_id
                    if workflow == 'design':
                        deck.generation.update(content_run_id=str(artifacts['storyboard'].get('source_run_id') or ''), design_provider=provider_name,
                                               design_run_id=run_id,
                                               storyboard_sha256=hashlib.sha256(Outline.model_validate(artifacts['outline']).model_dump_json().encode()).hexdigest())
                        if provider_name == 'mock' and brief.style == 'custom':
                            from app.schemas import AITrace
                            for slide in deck.slides: slide.ai = AITrace(provider='mock', model=model or 'demo', instruction='MOCK custom design', created_at='')
                    if brief.style == 'template' and artifacts['template'].get('spec', {}).get('style_profile'):
                        deck.generation['template_run_id'] = run_id
                    if profile:
                        if artifacts.get('composition_version') not in ('2.0','2.1','2.2'):deck = apply_profile(deck, profile)
                        import json
                        deck.generation.update(style_profile_run_id=run_id, style_profile_sha256=hashlib.sha256(json.dumps(artifacts['style_profile'], sort_keys=True).encode()).hexdigest())
                    if artifacts.get('plan'):
                        for slide, planned in zip(deck.slides, artifacts['plan']['slides']): slide.source_chunk_ids = planned['source_ids']
                        deck.generation.update(plan_version='1.0', plan_run_id=run_id, slide_count_mode=brief.slide_count_mode,
                                               source_sha256=artifacts['plan']['source_sha256'], context_tokens=str(context_length))
                    if material.text:
                        deck.generation.update(source_sha256=artifacts["source_material"]["sha256"], context_tokens=str(context_length))
                    artifact = deck.model_dump(mode="json")
                elif stage=='asset_plan':
                    from app.asset_orchestration import build
                    if artifacts['visual_assets_version']=='2.0':
                        from app.asset_engine_v2 import bind_canonical_prompts
                        artifacts['compose']=bind_canonical_prompts(Presentation.model_validate(artifacts['compose']),Outline.model_validate(artifacts['outline']),artifacts).model_dump(mode='json')
                    artifacts['preliminary_compose']=artifacts['compose']
                    artifacts['preliminary_composition_report']=artifacts['composition_report']
                    artifact=build(Presentation.model_validate(artifacts['compose']),Outline.model_validate(artifacts['outline']),brief,artifacts,self.images.provider.name).model_dump(mode='json')
                    if artifacts['visual_assets_version']=='2.0':
                        from app.asset_contracts import AssetPlan
                        from app.asset_engine_v2 import upgrade
                        async with self.resources.lease(provider,run_id):
                            artifact=(await upgrade(self,run_id,AssetPlan.model_validate(artifact),brief,provider,artifacts,checkpoint)).model_dump(mode='json')
                elif stage=='assets':
                    from app.asset_orchestration import execute as execute_assets
                    ready=await execute_assets(self,run_id,Presentation.model_validate(artifacts['preliminary_compose']),brief,artifacts,checkpoint)
                    if not ready:
                        self.update(run_id,status='awaiting_selection',artifacts=dict(artifacts),error=None)
                        return
                    artifact={'ready':True}
                elif stage=='media_compose':
                    from app.asset_orchestration import compose as compose_media
                    deck=await compose_media(self,Presentation.model_validate(artifacts['preliminary_compose']),brief,artifacts,checkpoint)
                    artifacts['compose']=deck.model_dump(mode='json')
                    artifact={'ready':True}
                elif stage == 'experimental_design':
                    from app.experimental_engine import choose_slide_async,input_hash,validate_partial,VERSION
                    from app.typography_contracts import TypographyPolicy
                    from app.schemas import Slide
                    deck=Presentation.model_validate(artifacts['compose'])
                    typography_policy=TypographyPolicy.model_validate(artifacts['typography_policy'])
                    saved=artifacts.setdefault('experimental_design_partial',[])
                    validate_partial(deck,saved,typography_policy,artifacts['experimental_design_version'])
                    phase='rich' if artifacts['experimental_design_version']=='canvas-rich.v1' else 'editorial'
                    previous=None
                    if measurement_session is not None:
                        from app.composition_checkpoints import identity,verify_identity
                        for index,entry in enumerate(saved):
                            contract=identity(deck,deck.slides[index],policy=typography_policy,phase=phase,position=index,previous=previous,
                                image_loader=AssetStore(self.store).loader(project_id),font_loader=FontStore(self.store).loader(project_id))
                            verify_identity(entry.get('shared_core_checkpoint'),contract)
                            selected=Slide.model_validate(entry['slide'],context={'canvas':CanvasContext.from_presentation(deck)})
                            previous={'strategy':entry['report']['selected_strategy'],'intent':entry['report'].get('source_intent'),
                                'icons':[e.icon_id for e in selected.elements if e.kind=='icon']}
                    if saved:
                        last=saved[-1];last_slide=Slide.model_validate(last['slide'],context={'canvas':CanvasContext.from_presentation(deck)})
                        previous={'strategy':last['report']['selected_strategy'],'intent':last['report'].get('source_intent'),
                            'icons':[e.icon_id for e in last_slide.elements if e.kind=='icon']}
                    for index in range(len(saved),len(deck.slides)):
                        source=deck.slides[index]
                        contract=None;kwargs={}
                        if measurement_session is not None:
                            contract=identity(deck,source,policy=typography_policy,phase=phase,position=index,previous=previous,
                                image_loader=AssetStore(self.store).loader(project_id),font_loader=FontStore(self.store).loader(project_id))
                            kwargs={'measurement_session':measurement_session,'strict_core':True,'design_mode':'rich' if phase=='rich' else 'editorial'}
                        result,layout_report=await choose_slide_async(deck,source,index,
                            AssetStore(self.store).loader(project_id),FontStore(self.store).loader(project_id),typography_policy,previous,**kwargs)
                        deck.slides[index]=result
                        saved.append({'input':source.model_dump(mode='json'),'input_sha256':input_hash(source,typography_policy),
                            'slide':result.model_dump(mode='json'),'report':layout_report,**({'shared_core_checkpoint':contract} if contract is not None else {})})
                        previous={'strategy':layout_report['selected_strategy'],'intent':layout_report.get('source_intent'),
                            'icons':[e.icon_id for e in result.elements if e.kind=='icon']};checkpoint()
                    for index,entry in enumerate(saved):
                        source=Slide.model_validate(entry['input'],context={'canvas':CanvasContext.from_presentation(deck)})
                        if entry['input_sha256']!=input_hash(source,typography_policy):raise ValueError('Experimental design checkpoint input changed')
                        deck.slides[index]=Slide.model_validate(entry['slide'],context={'canvas':CanvasContext.from_presentation(deck)})
                    deck.generation['experimental_design_version']=artifacts['experimental_design_version']
                    artifacts['compose']=deck.model_dump(mode='json')
                    artifacts['experimental_design_report']={'version':artifacts['experimental_design_version'],'slides':[entry['report'] for entry in saved],
                        'candidate_count':sum(entry['report']['candidate_count'] for entry in saved),
                        'fallbacks':[entry['report']['slide_position'] for entry in saved if entry['report']['fallback']],
                        'seconds':round(sum(entry['report']['seconds'] for entry in saved),4),
                        'cpu_seconds':round(sum(entry['report']['cpu_seconds'] for entry in saved),4),'model_calls':0,'gpu_calls':0}
                    artifacts.pop('experimental_design_partial',None)
                    if artifacts.get('deck_director_version'):
                        from app.deck_quality import report as deck_report
                        artifacts['deck_quality_report']=deck_report(deck,artifacts['composition_report'])
                    artifact={'ready':True}
                elif stage == 'qa':
                    from app.renderers.engine import export_png, fit_scene_text
                    from app.visual import VisualReview
                    from io import BytesIO
                    from PIL import Image
                    deck = Presentation.model_validate(artifacts['compose'])
                    images, fonts = AssetStore(self.store).loader(project_id), FontStore(self.store).loader(project_id)
                    partial = artifacts.get('qa_partial', {})
                    if not partial:
                        if artifacts.get('professional_version') or artifacts.get('canvas_geometry_version') or artifacts.get('composition_version') in ('2.0','2.1','2.2'):
                            from app.renderers.engine import inspect_layout
                            adjustments=[]
                            overflows=await asyncio.to_thread(inspect_layout,deck,images,fonts)
                            if artifacts.get('professional_version') and overflows:
                                raise ValueError('Professional export overflow')
                        else:
                            deck, adjustments, overflows = await asyncio.to_thread(fit_scene_text, deck, images, fonts)
                        partial = {'adjustments': adjustments, 'overflows': overflows, 'slides': []}
                        if artifacts.get('visual_version')==3:
                            from app.design_system import DesignProfile,check_design as check_design_system
                            partial['design_checks']=check_design_system(deck,DesignProfile.model_validate(artifacts['design_profile']),images)
                            partial['design_checks']['shared_coverage_repairs']=[i+1 for i,s in enumerate(artifacts['visual']) if s.get('coverage_repaired')]
                        artifacts['compose'] = deck.model_dump(mode='json')
                        artifacts['qa_partial'] = partial; checkpoint()
                    if brief.vision_review:
                        async with self.resources.lease(provider,run_id if artifacts.get('visual_assets_version') else None):
                            for index in range(len(partial['slides']), len(deck.slides)):
                                png = await asyncio.to_thread(export_png, deck, index, images, fonts)
                                with Image.open(BytesIO(png)) as image:
                                    output = BytesIO(); image.convert('RGB').save(output, format='JPEG', quality=85)
                                data = output.getvalue()
                                scene=artifacts['professional_pages'][index]['actual'] if artifacts.get('professional_version') else artifacts['visual'][index]
                                payload = {'approved_slide': artifacts['outline']['slides'][index], 'scene': scene}
                                if artifacts.get('visual_version')==3:
                                    from app.design_system import DesignProfile,profile_guidance
                                    payload.update(design_context=profile_guidance(DesignProfile.model_validate(artifacts['design_profile'])),
                                        media_status=[{'has_pixels':bool(e.asset_id),'expected_placeholder':not bool(e.asset_id)} for e in deck.slides[index].elements if e.kind=='image'],
                                        measured_checks=partial.get('design_checks',{}))
                                async with asyncio.timeout(self.settings.inference_timeout):
                                    review = VisualReview.model_validate(await provider.review_slide(data, 'image/jpeg', payload))
                                partial['slides'].append({'position': index + 1, 'provider': provider_name,
                                    'image_sha256': hashlib.sha256(data).hexdigest(), **review.model_dump(mode='json')})
                                artifacts['qa_partial'] = partial
                                self.update(run_id, artifacts=dict(artifacts), progress=int((stage_index + (index + 1) / len(deck.slides)) * 100 / len(stages)))
                    artifact = {**partial, 'vision_enabled': brief.vision_review, 'mock': provider_name == 'mock',
                                'needs_review': bool(partial['overflows'] or partial.get('design_checks',{}).get('solid_color_issues') or partial.get('design_checks',{}).get('overlaps') or partial.get('design_checks',{}).get('shared_coverage_repairs') or any(s['issues'] for s in partial['slides']))}
                    artifacts.pop('qa_partial', None)
                    if artifacts.get('visual_assets_version') and (deck.generation.get('asset_completion')=='manual_pending' or artifacts.get('asset_assignment_warnings')):artifact['needs_review']=True
                    deck.generation['visual_needs_review'] = str(artifact['needs_review']).lower()
                    artifacts['compose'] = deck.model_dump(mode='json')
                else:
                    deck = Presentation.model_validate(artifacts["compose"])
                    html = render_html(deck, AssetStore(self.store).loader(project_id), FontStore(self.store).loader(project_id))
                    atomic_write(self.store.project_dir(project_id) / "runs" / run_id / "presentation.html", html)
                    artifact = {"sha256": hashlib.sha256(html.encode()).hexdigest(), "slide_count": len(deck.slides)}
                artifacts[stage] = artifact
                self.update(run_id, artifacts=dict(artifacts), progress=min(99, int((stage_index + 1) / len(stages) * 100)))
            with self.store.session.begin() as session:
                project = session.get(Project, project_id)
                if workflow == 'text':
                    project.storyboard = Storyboard(outline=Outline.model_validate(artifacts['outline']), source_run_id=run_id,
                                                    provider=provider_name, model=model or '').model_dump(mode='json')
                else:
                    project.presentation = Presentation.model_validate(artifacts["compose"]).model_dump(mode="json")
                    if workflow == 'design': project.storyboard = {**project.storyboard, 'status': 'designed'}
                project.revision += 1
                project.updated_at = now()
                run = session.get(Run, run_id)
                run.status, run.progress, run.error = "completed", 100, None
                run.updated_at = now()
                run.sequence += 1
            self.store.mirror(project_id)
            log.info("pipeline_completed run=%s project=%s", run_id, project_id)
        except asyncio.CancelledError:
            self.update(run_id, status="interrupted" if self.closing else "cancelled", error=None)
            raise
        except Exception as error:
            log.exception("pipeline_failed run=%s", run_id)
            message = str(error) or type(error).__name__
            if isinstance(error, (TimeoutError, httpx.TimeoutException)) and message in ("", "TimeoutError", "ReadTimeout", "ConnectTimeout"):
                message = f"Модель не ответила за {self.settings.inference_timeout:g} с на этапе «{stage}». Готовые этапы сохранены; задачу можно продолжить"
            self.update(run_id, status="failed", error=message[:1500])
        finally:
            if stage_token is not None: metrics.stage.reset(stage_token)
            if metric_token is not None: metrics.sink.reset(metric_token)
            with self.store.session() as session:
                final=session.get(Run,run_id)
            if final and final.artifacts.get('visual_assets_version'):
                from app.asset_orchestration import performance
                result=performance(self,run_id)
                intervals=final.artifacts.get('asset_performance',{}).get('intervals',[])
                result['intervals']=[*intervals,dict(seconds=round(time.perf_counter()-interval_start,3),status=final.status,stage=final.stage)]
                self.update(run_id,artifacts={**final.artifacts,'asset_performance':result})

    async def cancel(self, run_id):
        with self.store.session() as session:
            run = session.get(Run, run_id)
            if run is None:
                raise KeyError("Run not found")
            if run.status not in ACTIVE:
                raise Conflict("Only active generation can be cancelled")
        task = self.tasks.get(run_id)
        if task:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        # A queued task can be cancelled before its coroutine enters the try block.
        self.update(run_id, status="cancelled", error=None)

    def resume(self, run_id):
        with self.store.session.begin() as session:
            run = session.get(Run, run_id)
            if run is None:
                raise KeyError("Run not found")
            if run.status not in ("cancelled", "failed", "interrupted", "awaiting_selection"):
                raise Conflict("This run cannot be resumed")
            active=self.active_run(session, run.project_id)
            if active and active.id!=run.id and not (isinstance(active,ImageTask) and active.input.get('parent_run_id')==run.id):
                raise Conflict("Another generation is active")
            if run.status=='awaiting_selection' and any(r['status']=='awaiting_selection' for r in run.artifacts.get('asset_plan',{}).get('resources',[])):
                raise Conflict('Choose one variant or explicitly omit every optional pending resource before continuing')
            project = session.get(Project, run.project_id)
            if project is None or project.deleted_at:
                raise KeyError("Project not found")
            if project.brief != run.input:
                raise Conflict("The brief changed. Start a new generation instead")
            if project.updated_at > run.updated_at:
                raise Conflict("The project was edited after this run. Start a new generation instead")
            if run.stage == "outline" and run.error and ("Timeout" in run.error or "не ответила за" in run.error):
                run.artifacts = {**run.artifacts, "outline_batch_limit": 1}
            run.status, run.error = "queued", None
            run.sequence += 1
            run.updated_at = now()
        self.launch(run_id)

    async def shutdown(self):
        self.closing = True
        tasks = list(self.tasks.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
