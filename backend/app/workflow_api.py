"""Review text, approve it, then design the immutable approved outline."""
import asyncio
from typing import Literal
from uuid import UUID, uuid4

from fastapi import Request
from fastapi.responses import Response
from app.assets import AssetError, AssetStore
from app.db import DesignTemplate, Run, now, project_data, run_data
from app.fonts import FontStore
from app.materials import SourceMaterial, context_settings, input_tokens
from app.pipeline import Conflict
from app.regeneration import cancellable
from app.schemas import (AppliedTemplate, Brief, DesignStart, Outline, OutlineSlide, RevisionRequest, Storyboard,
                         StoryboardUpdate, StylePreviewRequest, TemplatePreviewRequest, TextRewriteRequest)
from app.templates import compose_template, template_spec
from app.themes import all_layouts, restyle


def preview_outline():
    return Outline(slides=[OutlineSlide(title=title, purpose='Authored preview', bullets=bullets, image_prompt='Authored illustration placeholder') for title, bullets in (
        ('Пространство для ваших идей', ['Понятная структура', 'Выразительный визуальный язык']),
        ('Три шага к результату', ['Соберите факты', 'Выделите главное', 'Расскажите историю']),
        ('Текст и изображение', ['Короткие тезисы помогают объяснить идею', 'Иллюстрация раскрывает контекст']),
        ('Один ясный тезис', ['Сильная презентация начинается с понятной мысли']),
        ('Переходим к действию', ['Согласуйте следующий шаг', 'Определите ответственных']))])


def install(app, store, settings, get_project, editable):
    def touched(project):
        project.revision += 1; project.updated_at = now()

    def saved_story(project):
        if not project.storyboard: raise Conflict('Сначала подготовьте текст слайдов')
        return Storyboard.model_validate(project.storyboard)

    @app.post('/api/projects/{project_id}/storyboard/generate', status_code=202)
    async def generate_text(project_id: UUID, update: RevisionRequest):
        run_id = app.state.pipeline.start(str(project_id), 'text', update.revision)
        with store.session() as session: return run_data(session.get(Run, run_id))

    @app.put('/api/projects/{project_id}/storyboard')
    async def save_text(project_id: UUID, update: StoryboardUpdate):
        with store.session.begin() as session:
            project = editable(session, str(project_id), update.revision)
            story = saved_story(project) if project.storyboard else Storyboard(outline=update.outline, provider='manual')
            if len(update.outline.slides) != len(story.outline.slides): raise AssetError('Число слайдов изменяется через новую генерацию текста')
            story.outline = update.outline; story.status = 'draft'
            story.rewritten.update(update.rewrite_providers)
            project.storyboard = story.model_dump(mode='json'); touched(project); result = project_data(project)
        store.mirror(str(project_id)); return result

    @app.post('/api/projects/{project_id}/storyboard/approve')
    async def approve(project_id: UUID, update: StoryboardUpdate):
        with store.session.begin() as session:
            project = editable(session, str(project_id), update.revision); story = saved_story(project)
            if len(update.outline.slides) != len(story.outline.slides): raise AssetError('Число слайдов изменяется через новую генерацию текста')
            story.outline = update.outline; story.status = 'approved'
            story.rewritten.update(update.rewrite_providers)
            project.storyboard = story.model_dump(mode='json'); touched(project); result = project_data(project)
        store.mirror(str(project_id)); return result

    @app.post('/api/projects/{project_id}/storyboard/rewrite')
    async def rewrite(project_id: UUID, update: TextRewriteRequest, request: Request):
        with store.session() as session:
            project = editable(session, str(project_id), update.revision); story = saved_story(project)
            if len(update.outline.slides) != len(story.outline.slides) or update.position > len(story.outline.slides): raise AssetError('Слайд отсутствует')
            brief = Brief.model_validate(project.brief)
            payload = {'mode': 'text_slide', 'language': brief.language, 'audience': brief.audience,
                       'position': update.position, 'total': len(story.outline.slides), 'selected': update.outline.slides[update.position - 1].model_dump(mode='json'),
                       'neighbors': [{'position': i + 1, 'title': item.title} for i, item in enumerate(update.outline.slides) if abs(i + 1 - update.position) == 1]}
            source = session.get(Run, str(story.source_run_id)) if story.source_run_id else None
            if source and source.project_id == str(project_id) and source.artifacts.get('plan'):
                plan = source.artifacts['plan']; planned = plan['slides'][update.position - 1]
                text = SourceMaterial(Brief.model_validate(source.input)).text or source.input['topic']
                passages = [{'id': c['id'], 'text': text[c['start']:c['end']]} for c in plan['source'] if c['id'] in planned['source_ids']]
                payload['evidence'] = passages
                context, output = context_settings(settings, settings.provider, brief)
                from app.providers.requests import regeneration_messages
                if input_tokens(regeneration_messages(payload, update.instruction)) + min(output, context - 1024) > context:
                    payload['evidence'] = [e for e in plan['events'] if e['id'] in planned['event_ids']]
                    payload['source_mode'] = 'semantic_summary'
        from app.providers.requests import regeneration_messages
        context, output = context_settings(settings, settings.provider, brief)
        if input_tokens(regeneration_messages(payload, update.instruction)) + min(output, context - 1024) > context:
            raise AssetError('Слайд не помещается в контекст; увеличьте окно модели')
        provider = app.state.pipeline.registry.get(settings.provider, brief.context_tokens)
        async def work():
            async with app.state.pipeline.resources.lease(provider):
                async with asyncio.timeout(settings.inference_timeout):
                    return await provider.regenerate(payload, update.instruction, OutlineSlide, lambda value: None)
        try: result = OutlineSlide.model_validate(await cancellable(request, work()))
        except TimeoutError as error: raise Conflict('Модель не ответила вовремя; текст не изменён') from error
        except ValueError as error: raise AssetError(str(error)) from error
        with store.session() as session: editable(session, str(project_id), update.revision)
        return {'slide': result.model_dump(mode='json'), 'provider': settings.provider, 'mock': settings.provider == 'mock',
                'source_mode': payload.get('source_mode', 'local_source' if payload.get('evidence') else 'slide_only')}

    @app.post('/api/projects/{project_id}/design', status_code=202)
    async def design(project_id: UUID, update: DesignStart):
        try: run_id = app.state.pipeline.start(str(project_id), 'design', update.revision, update.design)
        except Conflict: raise
        except ValueError as error: raise AssetError(str(error)) from error
        with store.session() as session: return run_data(session.get(Run, run_id))

    @app.post('/api/templates/{template_id}/preview')
    async def preview(template_id: UUID, update: TemplatePreviewRequest, compact: bool=False):
        with store.session() as session:
            row = session.get(DesignTemplate, str(template_id))
            if row is None: raise KeyError('Template not found')
            spec = template_spec(row); applied = AppliedTemplate(template_id=template_id, name=row.name, spec=spec)
        choices = {**update.design.model_dump(mode='json'), 'style': 'template', 'template_id': str(template_id), 'layout_choices': {}}
        brief = Brief(name='Знакомство с идеей', topic='Демонстрационное содержимое шаблона', **choices)
        if spec.professional:
            from app.adaptive_pipeline import preview as measured_preview
            try:
                return await asyncio.to_thread(measured_preview,spec.model_dump_json(),brief.model_dump_json(),compact)
            except ValueError as error:
                raise AssetError(str(error)) from error
        # Explicit samples demonstrate several real available layouts.
        brief.layout_choices = {i: name for i, name in ((2, 'cards'), (3, 'split_media'), (4, 'statement')) if name in all_layouts(spec)}
        try: return compose_template(str(uuid4()), brief, preview_outline(), 'mock' if spec.source_provider == 'mock' else 'manual', 'authored-preview', applied).model_dump(mode='json')
        except ValueError as error: raise AssetError(str(error)) from error

    @app.post('/api/design-presets/{preset}/preview')
    async def preset_preview(preset: Literal['editorial', 'midnight', 'botanical'], update: TemplatePreviewRequest):
        from app.presentation import compose
        from app.schemas import TemplateSpec
        from app.templates import _layout
        from app.themes import enhance
        brief = Brief.model_validate({**update.design.model_dump(mode='json'), 'name': 'Знакомство с идеей',
            'topic': 'Демонстрационное содержимое оформления', 'style': preset, 'template_id': None,
            'template_variant': None, 'template_tint': None, 'layout_choices': {}})
        deck = compose(str(uuid4()), brief, preview_outline(), 'manual', 'authored-preview')
        if brief.heading_font or brief.body_font or brief.typography_scale != 1:
            spec = enhance(TemplateSpec(theme=deck.theme, cover=_layout(deck.slides[0]), content=_layout(deck.slides[1]), closing=_layout(deck.slides[-1])))
            deck = restyle(deck, spec, brief)
        return deck.model_dump(mode='json')

    @app.get('/api/templates/{template_id}/fonts/{font_id}')
    async def preview_font(template_id: UUID, font_id: UUID):
        import hashlib
        from app.templates import TemplateStore
        with store.session() as session:
            row = session.get(DesignTemplate, str(template_id))
            metadata = row.fonts.get(str(font_id)) if row else None
            if not metadata: raise KeyError('Template font not found')
            try: content = (TemplateStore(store).folder(template_id) / 'fonts' / f'{font_id}.woff2').read_bytes()
            except OSError as error: raise KeyError('Template font not found') from error
            if hashlib.sha256(content).hexdigest() != metadata['sha256']: raise AssetError('Template font is damaged')
        return Response(content, media_type='font/woff2')

    @app.post('/api/projects/{project_id}/style-preview')
    async def style_preview(project_id: UUID, update: StylePreviewRequest):
        if update.presentation.project_id != project_id: raise AssetError('Presentation belongs to another project')
        if update.presentation.canvas:raise Conflict('Legacy template geometry cannot be applied to a canvas page without an explicit adaptation policy')
        with store.session() as session:
            editable(session, str(project_id), update.revision)
            AssetStore(store).validate_references(session, update.presentation); FontStore(store).validate_references(session, update.presentation)
            row = session.get(DesignTemplate, str(update.design.template_id)) if update.design.template_id else None
            if not row: raise KeyError('Template not found')
            # Restyling does not import template font files: existing uploaded fonts
            # stay owned by this project, and font pairs use built-in families.
            spec = template_spec(row)
            if spec.professional:
                raise Conflict('Professional применяется только при первоначальном оформлении')
            spec.theme.font_asset_id = None
            try: result = restyle(update.presentation, spec, update.design)
            except ValueError as error: raise AssetError(str(error)) from error
            result.generation.update(restyle_template_id=row.id, restyle_template_name=row.name)
            if spec.style_profile:
                from app.style_profiles import mark_mock_profile
                result = mark_mock_profile(result, spec.style_profile)
            if spec.source_provider == 'mock':
                from app.schemas import AITrace
                result.generation['style_mock'] = 'true'
                for slide in result.slides: slide.ai = AITrace(provider='mock', model='saved-style-demo', instruction='MOCK saved template style', created_at='')
        return result.model_dump(mode='json')
