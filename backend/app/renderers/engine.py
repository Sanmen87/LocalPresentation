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
    """Six candidates, six size probes/text, two batched measurement rounds; one browser.

    Probe nodes are trusted clones of escaped text, removed before final QA.
    Font-face bytes are verified before rendering; CDP checks actual custom faces.
    """
    if not 1<=len(candidates)<=6:raise ValueError('Typography candidate budget exceeded')
    from app.typography_layout import preferred_size
    requests=[]
    for candidate, plan in zip(candidates, plans):
        entries={}
        if plan.get('original'):
            requests.append(entries)
            continue
        for e in candidate.elements:
            if e.kind!='text':continue
            r=policy.roles[e.text_style.role if e.text_style else e.role if e.role in ('footer','eyebrow') else 'body'];target=preferred_size(e,policy) if e.text_style else e.font_size
            sizes=sorted({r.minimum,*[round(r.minimum+(target-r.minimum)*i/5) for i in range(1,6)]})
            entries[str(e.id)]={'sizes':sizes,'target':target}
        requests.append(entries)
    with rendered_page(render_html(deck.model_copy(update={'slides':candidates}),image_loader,font_loader)) as page:
        probes=page.evaluate("""({requests,plans}) => {
          const slides=[...document.querySelectorAll('.slide')];
          const probeRoot=document.createElement('div'); probeRoot.id='typography-probes';document.body.append(probeRoot);
          const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d');const batches=[];
          for(let index=0;index<slides.length;index++) {
            const slide=slides[index],nodes=new Map([...slide.querySelectorAll('[data-kind=text]')].map(e=>[e.dataset.elementId,e]));
            const widths={},itemRequests=requests[index],groups=plans[index].groups;
            if(plans[index].original){batches.push({jobs:[],widths});continue;}
            for(const g of groups) {
              let natural=0;
              for(const [id,e] of nodes) if(e.dataset.groupId===g.id) {
                const css=getComputedStyle(e);ctx.font=`${css.fontWeight} ${itemRequests[id].target}px ${css.fontFamily}`;
                natural=Math.max(natural,...e.textContent.split('\\n').map(s=>ctx.measureText(s).width));
              }
              widths[g.id]=plans[index].process||plans[index].fixed_group_widths?g.width:Math.min(g.width,Math.max(Math.min(220,g.width),Math.ceil(natural)+2*g.padding+(g.leading||0)+8));
            }
            const jobs=[];
            for(const [id,e] of nodes) for(const size of itemRequests[id].sizes) {
              const copy=e.cloneNode(true),group=groups.find(g=>g.id===e.dataset.groupId);let width=e.clientWidth;
              if(group)width=widths[group.id]-2*group.padding-(group.leading||0);
              Object.assign(copy.style,{position:'absolute',left:'-20000px',top:'0px',height:'auto',maxHeight:'none',width:width+'px',fontSize:size+'px',overflow:'visible',transform:'none'});
              probeRoot.append(copy);jobs.push({id,size,copy});
            }
            batches.push({jobs,widths});
          }
          const result=batches.map(batch=>{const output={group_widths:batch.widths};for(const job of batch.jobs){const e=job.copy;const range=document.createRange();range.selectNodeContents(e);const rects=[...range.getClientRects()].filter(r=>r.width>0);const height=Math.max(e.getBoundingClientRect().height,e.scrollHeight);
            (output[job.id] ||= {variants:[]}).variants.push({size:job.size,height,line_count:Math.max(1,new Set(rects.map(r=>Math.round(r.y))).size),width:e.clientWidth});}return output;});
          probeRoot.remove();return result;
        }""",{'requests':requests,'plans':plans})
        optimized=[adapt(s,plan,probe,policy) for s,plan,probe in zip(candidates,plans,probes)]
        updates=[[dict(id=str(e.id),x=e.x,y=e.y,width=e.width,height=e.height,size=e.font_size) for e in s.elements if e.kind!='connector'] for s in optimized]
        page.evaluate("""updates=>{[...document.querySelectorAll('.slide')].forEach((slide,i)=>{for(const u of updates[i]){const e=slide.querySelector(`[data-element-id="${u.id}"]`);Object.assign(e.style,{left:u.x+'px',top:u.y+'px',width:u.width+'px',height:u.height+'px',fontSize:u.size+'px'});}})}""",updates)
        measured=page.locator('.slide').evaluate_all("""slides=>slides.map(slide=>{const outer=slide.getBoundingClientRect();return [...slide.querySelectorAll('.element,.effect-caption')].map(e=>{
          const r=e.getBoundingClientRect(),lines=new Map();if(e.dataset.kind==='text'){const walker=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);while(walker.nextNode()){const range=document.createRange();range.selectNodeContents(walker.currentNode);for(const q of range.getClientRects()){if(q.width<=0)continue;const key=Math.round(q.y);const previous=lines.get(key);lines.set(key,previous?{x:Math.min(previous.x,q.x),right:Math.max(previous.right,q.right),height:Math.max(previous.height,q.height)}:{x:q.x,right:q.right,height:q.height});}}}
          return {id:e.dataset.elementId||e.closest('[data-element-id]').dataset.elementId,caption:e.classList.contains('effect-caption'),kind:e.dataset.kind||'caption',x:r.x-outer.x,y:r.y-outer.y,width:r.width,height:r.height,scroll_height:e.scrollHeight,scroll_width:e.scrollWidth,client_height:e.clientHeight,client_width:e.clientWidth,
            painted_area:[...lines.values()].reduce((s,l)=>s+(l.right-l.x)*l.height,0),line_count:lines.size,max_line_width:Math.max(0,...[...lines.values()].map(l=>l.right-l.x)),characters:Array.from(e.textContent||'').length};});})""")
        cdp=page.context.new_cdp_session(page);cdp.send('DOM.enable');cdp.send('CSS.enable');document=cdp.send('DOM.getDocument')['root']['nodeId'];audit={}
        for s in optimized:
            for e in s.elements:
                if e.kind!='text' or not e.font_asset_id or str(e.font_asset_id) in audit:continue
                node=cdp.send('DOM.querySelector',{'nodeId':document,'selector':f'.slide [data-element-id="{e.id}"]'})['nodeId']
                used=cdp.send('CSS.getPlatformFontsForNode',{'nodeId':node})['fonts'];audit[str(e.font_asset_id)]=used
                if any(not f['isCustomFont'] and f['glyphCount'] for f in used):raise ValueError('Actual typography rendering used an unembedded fallback font')
        cdp.detach()
        return optimized,measured,probes,{'browser_sessions':1,'measurement_rounds':2,'font_probes':sum(len(v['variants']) for p in probes for k,v in p.items() if k!='group_widths'),'font_audit':audit}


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
