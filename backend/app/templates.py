"""Local style library. Content is stripped; fonts are copied, never shared by path."""
from __future__ import annotations

import hashlib
import logging
import re
import shutil
from functools import lru_cache
from uuid import UUID, uuid4, uuid5

from sqlalchemy import func, select

from app.assets import AssetError
from app.core import atomic_write, write_json
from app.db import DesignTemplate, FontAsset, PendingTemplatePurge, Run, font_data
from app.fonts import FontStore
from app.backgrounds import effective_style, tint_background, tint_color
from app.style_profiles import mark_mock_profile
from app.schemas import AppliedTemplate, Brief, Element, Presentation, Slide, TemplateBlock, TemplateLayout, TemplateSpec, StyleProfile
from app.themes import all_layouts, choose_layout, enhance, selected_spec
from app.catalog import catalog_metadata, order_summaries


@lru_cache(maxsize=1)
def catalog_categories():
    return {key: value['category'] for key, value in catalog_metadata().items()}


def template_spec(row):
    spec = TemplateSpec.model_validate(row.spec)
    return enhance(spec, catalog_categories().get(row.builtin_key, 'personal'), catalog=True) if row.builtin_key else spec


def supports_images(spec):
    if spec.professional:return True
    return any(b.slot == 'image' for b in spec.layouts.get('split_media', spec.content).elements) if spec.version == '2.0' else all(any(b.slot == 'image' for b in layout.elements) for layout in (spec.cover, spec.content, spec.closing))


def summary(row):
    spec = template_spec(row)
    preview_style = spec.theme.background_style if spec.professional else effective_style(spec.cover, spec.theme)
    pro = spec.professional
    tint_style = next((style for layout in (spec.cover, spec.content, spec.closing)
                       if (style := effective_style(layout, spec.theme)) and (style.layers or style.pattern)), None)
    return {"id": row.id, "name": row.name, "description": row.description, "revision": row.revision,
            **{key: value for key, value in catalog_metadata().get(row.builtin_key, {'catalog_collection': 'personal', 'catalog_order': 200}).items() if key != 'category'},
            "created_at": row.created_at, "category": row.category, "builtin_key": row.builtin_key,
            "theme": spec.theme.model_dump(mode="json"), "font_count": len(row.fonts),
            "tint_color": None if pro else tint_color(tint_style),
            "supports_images": supports_images(spec),
            **({'professional':pro.model_dump(mode='json')} if pro else {}),
            'version': spec.version, 'variants': [v.model_dump(mode='json') for v in spec.variants],
            'layouts': list(all_layouts(spec)), 'tokens': spec.tokens.model_dump(mode='json') if spec.tokens else None,
            "source_provider": spec.source_provider, "preview_background": spec.theme.background if pro else spec.cover.background or spec.theme.background,
            "preview_style": preview_style.model_dump(mode="json") if preview_style is not None else None}


def font_ids(spec):
    ids = {str(block.element.font_asset_id) for layout in all_layouts(spec).values() for block in layout.elements if block.element.font_asset_id}
    if spec.theme.font_asset_id:
        ids.add(str(spec.theme.font_asset_id))
    return ids


def _layout(slide):
    blocks = []
    for source in slide.elements:
        element = source.model_copy(deep=True)
        element.ai = None
        element.image_generation = None
        if element.effects:element.effects.caption=''
        element.alt = ""
        if element.kind != "text": element.text = ""
        if element.kind == "image":
            slot = "image"; element.asset_id = None; element.image_prompt = "Pending illustration"; element.alt = ""
        elif element.kind in ("shape", "connector"):
            slot = "decoration"; element.text = ""
        else:
            slot = "title" if element.role == "title" else "page" if element.role == "footer" and re.fullmatch(r"\s*\d+\s*/\s*\d+\s*", element.text) else "project" if element.role == "footer" else "eyebrow" if element.role == "eyebrow" else "body"
            element.text = {"title": "Title", "body": "Text", "project": "Project", "page": "01 / 03", "eyebrow": "OVERVIEW"}[slot]
        blocks.append(TemplateBlock(slot=slot, element=element))
    if not any(block.slot == "title" for block in blocks) or not any(block.slot == "body" for block in blocks):
        raise AssetError("В каждом выбранном макете должны быть заголовок и основной текст")
    return TemplateLayout(elements=blocks, background=slide.background, background_style=slide.background_style)


class TemplateStore:
    def __init__(self, store):
        self.store = store

    def folder(self, template_id):
        return self.store.directory / "templates" / str(UUID(str(template_id)))

    def mirror(self):
        with self.store.session() as session:
            rows = list(session.scalars(select(DesignTemplate).order_by(DesignTemplate.created_at.desc())))
            write_json(self.store.directory / "templates" / "index.json", order_summaries([summary(row) for row in rows]))
            for row in rows:
                write_json(self.folder(row.id) / "template.json", {**summary(row), "spec": row.spec, "fonts": row.fonts})

    def create(self, session, project, request):
        if session.scalar(select(func.count()).select_from(DesignTemplate).where(DesignTemplate.builtin_key.is_(None))) >= 100:
            raise AssetError("В библиотеке уже 100 шаблонов; удалите ненужные")
        deck = request.presentation
        content = next((slide for slide in deck.slides if slide.id == request.content_slide_id), None)
        if content is None:
            raise AssetError("Выбранный основной слайд отсутствует")
        provider = deck.generation.get("template_provider") or deck.generation.get("provider", "manual")
        spec = TemplateSpec(theme=deck.theme.model_copy(deep=True), cover=_layout(deck.slides[0]), content=_layout(content), closing=_layout(deck.slides[-1]),
                            design_prompt=(deck.generation.get("design_prompt") or project.brief.get("design_prompt", ""))[:3000],
                            source_provider=provider if provider in ("mock", "lmstudio", "ollama") else "manual")
        if deck.generation.get('style_tokens'):
            from app.schemas import ThemeTokens
            from app.themes import bind_tokens
            spec.version = '2.0'; spec.tokens = ThemeTokens.model_validate_json(deck.generation['style_tokens'])
            design_run = session.get(Run, deck.generation['design_run_id']) if deck.generation.get('design_run_id') else None
            if design_run and design_run.project_id == project.id and design_run.artifacts.get('template'):
                family = AppliedTemplate.model_validate(design_run.artifacts['template']).spec
                spec.layouts = {name: layout.model_copy(deep=True) for name, layout in family.layouts.items()}
                spec.variants = [variant.model_copy(deep=True) for variant in family.variants]
            bind_tokens(spec)
        source_run = deck.generation.get('style_profile_run_id') or deck.generation.get('template_run_id')
        if source_run:
            run = session.get(Run, source_run)
            if run and run.project_id == project.id:
                profile = run.artifacts.get('style_profile') or run.artifacts.get('template', {}).get('spec', {}).get('style_profile')
                if profile: spec.style_profile = StyleProfile.model_validate(profile)
        tid = str(uuid4()); fonts = {}
        for fid in font_ids(spec):
            content = FontStore(self.store).get(project.id, fid)
            asset = session.get(FontAsset, fid)
            if asset is None or asset.project_id != project.id:
                raise AssetError("Шрифт не принадлежит исходному проекту")
            fonts[fid] = {**{key: value for key, value in font_data(asset).items() if key != "project_id"}, "sha256": hashlib.sha256(content).hexdigest()}
            atomic_write(self.folder(tid) / "fonts" / f"{UUID(fid)}.woff2", content)
        row = DesignTemplate(id=tid, name=request.name, description=request.description, category=request.category, spec=spec.model_dump(mode="json"), fonts=fonts)
        session.add(row); session.flush()
        return summary(row)

    def attach(self, session, project, brief: Brief):
        if brief.style != "template":
            project.template_snapshot = None
            return brief
        previous = project.template_snapshot
        if previous and str(previous.get("template_id")) == str(brief.template_id):
            applied = AppliedTemplate.model_validate(previous)
        else:
            row = session.get(DesignTemplate, str(brief.template_id))
            if row is None:
                raise KeyError("Saved template not found")
            spec = template_spec(row)
            if brief.include_images and not supports_images(spec):
                raise AssetError("Этот шаблон не содержит изображения во всех макетах; отключите места для изображений")
            mapping = {}
            for fid in font_ids(spec):
                metadata = row.fonts.get(fid)
                if metadata is None:
                    raise AssetError("В шаблоне отсутствуют метаданные шрифта")
                try:
                    content = (self.folder(row.id) / "fonts" / f"{UUID(fid)}.woff2").read_bytes()
                except OSError as error:
                    raise AssetError("Файл шрифта шаблона отсутствует; восстановите резервную копию") from error
                if len(content) != metadata["byte_size"] or hashlib.sha256(content).hexdigest() != metadata["sha256"]:
                    raise AssetError("Шрифт шаблона повреждён")
                mapping[fid] = FontStore(self.store).create(session, project.id, metadata["name"], (content, metadata["family"]))["id"]
            if spec.theme.font_asset_id:
                spec.theme.font_asset_id = UUID(mapping[str(spec.theme.font_asset_id)])
            for layout in all_layouts(spec).values():
                for block in layout.elements:
                    if block.element.font_asset_id:
                        block.element.font_asset_id = UUID(mapping[str(block.element.font_asset_id)])
            applied = AppliedTemplate(template_id=UUID(row.id), name=row.name, spec=spec)
        if brief.include_images and not supports_images(applied.spec):
            raise AssetError("Этот шаблон не содержит изображения во всех макетах; отключите места для изображений")
        project.template_snapshot = applied.model_dump(mode="json")
        return brief.model_copy(update={"design_prompt": applied.spec.design_prompt})

    def recover(self, template_id=None):
        success = True
        with self.store.session() as session:
            query = select(PendingTemplatePurge.template_id)
            ids = list(session.scalars(query.where(PendingTemplatePurge.template_id == template_id) if template_id else query))
        for tid in ids:
            try:
                folder = self.folder(tid); root = self.store.directory / "templates"
                if root.is_symlink() or root.resolve().parent != self.store.directory or folder.is_symlink() or folder.resolve().parent != root.resolve() or folder.resolve().name != tid:
                    raise OSError("Template path escapes data root")
                if folder.exists():
                    shutil.rmtree(folder)
                with self.store.session.begin() as session:
                    row = session.get(PendingTemplatePurge, tid)
                    if row:
                        session.delete(row)
            except OSError:
                logging.getLogger(__name__).exception("template_cleanup_pending template=%s", tid)
                success = False
        self.mirror()
        return success


def compose_template(project_id, brief, outline, provider, model, applied: AppliedTemplate):
    namespace = UUID(project_id); slides = []; spec = selected_spec(applied.spec, brief)
    if brief.template_tint:
        spec.theme.background_style = tint_background(spec.theme.background_style, brief.template_tint)
        for layout in all_layouts(spec).values():
            layout.background_style = tint_background(layout.background_style, brief.template_tint)
    for index, item in enumerate(outline.slides):
        sid = uuid5(namespace, f"slide-{index}")
        layout_name, layout = choose_layout(spec, item, index, len(outline.slides), brief.include_images, brief.layout_choices)
        body_count = sum(block.slot == "body" for block in layout.elements)
        body_index = 0; elements = []; id_map = {}
        for n, block in enumerate(layout.elements):
            element = block.element.model_copy(deep=True); element.id = uuid5(sid, f"template-{n}")
            if block.slot == "title": element.text = item.title
            elif block.slot == "body":
                start = body_index * len(item.bullets) // body_count; end = (body_index + 1) * len(item.bullets) // body_count
                body_index += 1
                if start == end: continue
                element.text = "\n".join(item.bullets[start:end])
            elif block.slot == "project": element.text = brief.name
            elif block.slot == "page": element.text = f"{index + 1:02d} / {len(outline.slides):02d}"
            elif block.slot == "eyebrow": element.text = "ОБЗОР" if brief.language == "ru" else "OVERVIEW"
            elif block.slot == "image":
                if not brief.include_images: continue
                element.asset_id = None; element.image_prompt = item.image_prompt; element.alt = item.title
            if element.text_style and element.text!=block.element.text:element.text_style.spans=[]
            elements.append(Element.model_validate(element.model_dump()))
            id_map[block.element.id] = element.id
        if provider == "mock":
            # Keep mock provenance visible even when the saved design has no eyebrow.
            from app.schemas import AITrace
            trace = AITrace(provider="mock", model=model or "deterministic-template", instruction="Template content generation", created_at="")
        else: trace = None
        elements = [element for element in elements if element.kind != 'connector' or (element.connector_from in id_map and element.connector_to in id_map)]
        for element in elements:
            if element.kind == 'connector':
                element.connector_from = id_map[element.connector_from]
                element.connector_to = id_map[element.connector_to]
        slides.append(Slide(id=sid, title=item.title, layout="custom", elements=elements, notes=item.notes, background=layout.background, background_style=layout.background_style, ai=trace))
    deck = Presentation(project_id=namespace, title=brief.name, language=brief.language, theme=spec.theme.model_copy(deep=True), slides=slides,
        generation={"provider": provider, "model": model or "deterministic-template", "prompt_version": "architect.v2+saved-template.v1",
                    "template_id": str(applied.template_id), "template_name": applied.name, "template_provider": spec.source_provider, "design_prompt": spec.design_prompt})
    deck.generation.update(template_version=spec.version, typography_scale=str(brief.typography_scale))
    if spec.tokens: deck.generation['style_tokens'] = spec.tokens.model_dump_json()
    return mark_mock_profile(deck, spec.style_profile) if spec.style_profile else deck
