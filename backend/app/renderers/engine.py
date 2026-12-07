from __future__ import annotations

import os
import threading
from contextlib import contextmanager
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.core import ROOT
from app.schemas import Presentation
from app.fonts import font_alias, referenced_fonts
from app.backgrounds import background_css, slide_background
from app.visual import connector_points
from app.block_effects import effect_styles

environment = Environment(loader=FileSystemLoader(Path(__file__).parent), autoescape=select_autoescape(default=True))
browser_lock = threading.Lock()


def render_html(deck: Presentation, image_loader=None, font_loader=None) -> str:
    strict=any(e.text_style for s in deck.slides for e in s.elements)
    if strict:
        from app.typography_fonts import audit_deck
        audit_deck(deck,font_loader)
    images = {}
    for slide in deck.slides:
        for element in slide.elements:
            if element.kind == "image" and element.asset_id:
                if image_loader is None:
                    raise ValueError("Image assets need a project-scoped loader")
                images[str(element.asset_id)] = image_loader(str(element.asset_id))
    fonts = {}
    for asset_id in referenced_fonts(deck):
        if font_loader is None:
            raise ValueError("Fonts need a project-scoped loader")
        fonts[font_alias(asset_id)] = font_loader(asset_id)
    font_weights={}
    if strict:
        from app.typography_fonts import from_uri
        for alias,uri in fonts.items():
            meta=from_uri(uri);font_weights[alias]=str(meta['weight_min']) if meta['weight_min']==meta['weight_max'] else f"{meta['weight_min']} {meta['weight_max']}"
    def family(element=None):
        if element is not None and element.font_asset_id:
            return font_alias(element.font_asset_id)
        if element is not None and element.font_family:
            return element.font_family
        return font_alias(deck.theme.font_asset_id) if deck.theme.font_asset_id else deck.theme.font
    mock_slides = {str(slide.id) for slide in deck.slides if slide.ai and slide.ai.provider == "mock" or any(el.ai and el.ai.provider == "mock" for el in slide.elements)}
    from app.typography_policy import text_segments
    from app.icons import CATALOG
    return environment.get_template("deck.html.j2").render(deck=deck, images=images, fonts=fonts, font_weights=font_weights, text_segments=text_segments, icon_paths=CATALOG, family=family, mock_slides=mock_slides, background_css=background_css, slide_background=slide_background, connector_points=connector_points, effect_styles=effect_styles)


def browser_available() -> bool:
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / ".cache/ms-playwright"))
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        return Path(playwright.chromium.executable_path).exists()


@contextmanager
def rendered_page(html: str):
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / ".cache/ms-playwright"))
    from playwright.sync_api import sync_playwright
    with browser_lock, sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1, java_script_enabled=False)
        try:
            context.route("**/*", lambda route: route.abort())
            page = context.new_page()
            page.set_content(html, wait_until="load", timeout=30000)
            page.evaluate("document.fonts.ready")
            yield page
        finally:
            context.close()
            browser.close()


def export_pdf(deck: Presentation, image_loader=None, font_loader=None) -> bytes:
    with rendered_page(render_html(deck, image_loader, font_loader)) as page:
        return page.pdf(prefer_css_page_size=True, print_background=True, tagged=True)


def export_png(deck: Presentation, slide_index: int, image_loader=None, font_loader=None) -> bytes:
    with rendered_page(render_html(deck, image_loader, font_loader)) as page:
        return page.locator(".slide").nth(slide_index).screenshot(type="png")


def inspect_layout(deck: Presentation, image_loader=None, font_loader=None) -> list[dict]:
    with rendered_page(render_html(deck, image_loader, font_loader)) as page:
        return page.locator(".element[data-kind='text'],.effect-caption").evaluate_all("""elements => elements.filter(el => el.scrollHeight > el.clientHeight + 1 || el.scrollWidth > el.clientWidth + 1).map(el => ({element_id: el.dataset.elementId || el.closest('[data-element-id]').dataset.elementId, issue: el.classList.contains('effect-caption') ? 'caption_overflow' : 'text_overflow'}))""")


def measure_candidates(deck, candidates, image_loader=None, font_loader=None):
    """One browser session for a bounded batch, addressed by index (IDs are shared).

    Candidates are private copies of ONE slide. Rendering does not persist this
    temporary multi-page document or reassign their stable IDs.
    """
    if not 1 <= len(candidates) <= 6:
        raise ValueError('Measure one to six composition candidates')
    temporary=deck.model_copy(update={'slides':candidates})
    with rendered_page(render_html(temporary,image_loader,font_loader)) as page:
        return page.locator('.slide').evaluate_all("""slides => slides.map(slide => {
          const outer = slide.getBoundingClientRect();
          return [...slide.querySelectorAll('.element,.effect-caption')].map(e => {
            const r=e.getBoundingClientRect();
            return {id:e.dataset.elementId || e.closest('[data-element-id]').dataset.elementId,
              caption:e.classList.contains('effect-caption'), kind:e.dataset.kind || 'caption',
              x:r.x-outer.x,y:r.y-outer.y,width:r.width,height:r.height,
              scroll_height:e.scrollHeight,scroll_width:e.scrollWidth,
              client_height:e.clientHeight,client_width:e.clientWidth};
          });
        })""")


def typography_candidates(deck,candidates,plans,policy,adapt,image_loader=None,font_loader=None):
    """Compatibility entry point; all strategies use the shared service."""
    from app.composition_measurement import measure
    return measure(deck,candidates,plans,policy,adapt,image_loader,font_loader)


def fit_scene_text(deck, image_loader=None, font_loader=None):
    """Bounded fitting using measured Chromium overflow; never changes text/frames."""
    import math
    adjustments = []
    for _ in range(3):
        with rendered_page(render_html(deck, image_loader, font_loader)) as page:
            overflows = page.locator(".element[data-kind='text']").evaluate_all("""els => els.filter(e => e.scrollHeight > e.clientHeight + 1 || e.scrollWidth > e.clientWidth + 1).map(e => ({id: e.dataset.elementId, ratio: Math.max(e.scrollHeight / e.clientHeight, e.scrollWidth / e.clientWidth)}))""")
        by_id = {item['id']: item['ratio'] for item in overflows}; changed = False
        for slide in deck.slides:
            for element in slide.elements:
                if str(element.id) not in by_id or element.font_size <= 16: continue
                before = element.font_size
                element.font_size = max(16, min(before - 1, math.floor(before / math.sqrt(by_id[str(element.id)]))))
                adjustments.append({'element_id': str(element.id), 'from': before, 'to': element.font_size}); changed = True
        if not changed: break
    return deck, adjustments, inspect_layout(deck, image_loader, font_loader)
