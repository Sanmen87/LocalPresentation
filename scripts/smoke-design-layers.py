"""Deterministic layer editing and gallery checks on one owned manual fixture."""
import argparse
from io import BytesIO
import json
import os
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import sync_playwright, expect
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(ROOT/'.cache/ms-playwright'))


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--url', default='http://127.0.0.1:5173'); args = parser.parse_args()
    output = ROOT/'test-results'; output.mkdir(exist_ok=True)
    name = 'Layers QA · '+uuid4().hex[:8]; pid = None
    with sync_playwright() as p:
        browser = p.chromium.launch(); context = browser.new_context(viewport={'width': 1600, 'height': 1100})
        page = context.new_page(); errors = []; page.on('pageerror', lambda error: errors.append(str(error)))
        def current(): return context.request.get(args.url+f'/api/projects/{pid}').json()
        def top_object(x, y):
            return page.evaluate('''([x,y]) => { const canvas=document.querySelector('.editable-canvas'); canvas.scrollIntoView({block:'center'});
                const r=canvas.getBoundingClientRect(); return document.elementsFromPoint(r.left+x*r.width/1280,r.top+y*r.width/1280)
                .map(e=>e.closest('[data-element-id]')?.getAttribute('data-element-id')).find(Boolean) }''', [x, y])
        try:
            created = context.request.post(args.url+'/api/projects', data={'name': name, 'topic': 'Authored manual layer fixture', 'slide_count': 3})
            assert created.ok; project = created.json(); pid = project['id']
            sample = context.request.post(args.url+'/api/design-presets/editorial/preview', data={'design': {'include_images': False}})
            assert sample.ok, sample.text(); deck = sample.json(); deck['project_id'] = pid; deck['title'] = name; deck['slides'] = deck['slides'][:3]
            saved = context.request.put(args.url+f'/api/projects/{pid}/presentation', data={'revision': project['revision'], 'presentation': deck})
            assert saved.ok, saved.text()
            body = next(e for e in deck['slides'][0]['elements'] if e['kind'] == 'text' and e['role'] == 'body')
            page.goto(args.url+'/#'+pid, wait_until='networkidle'); page.reload(wait_until='networkidle')
            page.get_by_role('button', name='Добавить блок', exact=True).click()
            page.get_by_role('button', name='Прямоугольник', exact=True).click()
            shape = page.locator('.editable-canvas [data-kind=shape][aria-pressed=true]'); sid = shape.get_attribute('data-element-id')
            page.get_by_role('spinbutton', name='X', exact=True).fill(str(body['x']))
            page.get_by_role('spinbutton', name='Y', exact=True).fill(str(body['y']))
            x, y = body['x'] + 25, body['y'] + 25
            assert top_object(x, y) == body['id'], 'A newly added shape must start behind text'
            page.get_by_role('button', name='На передний план', exact=True).click()
            assert top_object(x, y) == sid
            page.get_by_role('button', name='Отменить действие', exact=True).click()
            assert top_object(x, y) == body['id']
            page.get_by_role('button', name='Повторить действие', exact=True).click()
            assert top_object(x, y) == sid
            page.get_by_role('button', name='Слои', exact=True).click()
            page.locator(f'[data-layer-id="{body["id"]}"]').click()
            page.locator(f'[data-layer-id="{sid}"]').click()
            page.get_by_role('button', name='Под текст', exact=True).click()
            assert top_object(x, y) == body['id']
            # One-step commands are also available, independently of front/back.
            page.get_by_role('button', name='На слой выше', exact=True).click()
            page.get_by_role('button', name='На слой ниже', exact=True).click()
            assert top_object(x, y) == body['id']
            page.get_by_role('button', name='Сохранить', exact=True).click()
            expect(page.get_by_role('button', name='Сохранить', exact=True)).to_be_disabled()
            final = current(); elements = final['presentation']['slides'][0]['elements']
            added = next(e for e in elements if e['id'] == sid)
            assert added['kind'] == 'shape' and added['z_index'] < next(e for e in elements if e['id'] == body['id'])['z_index']
            for before in deck['slides'][0]['elements']:
                after = next(e for e in elements if e['id'] == before['id'])
                assert {k:v for k,v in before.items() if k != 'z_index'} == {k:v for k,v in after.items() if k != 'z_index'}
            page.reload(wait_until='networkidle')
            expect(page.locator('.editable-canvas')).to_be_visible()
            assert top_object(x, y) == body['id']
            page.get_by_role('button', name='Слои', exact=True).click()
            page.locator(f'[data-layer-id="{sid}"]').click()
            page.screenshot(path=str(output/'layers-desktop.png'), full_page=True, animations='disabled')
            page.set_viewport_size({'width': 390, 'height': 844})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
            page.screenshot(path=str(output/'layers-mobile.png'), full_page=True, animations='disabled')
            page.set_viewport_size({'width': 1600, 'height': 1100})
            page.get_by_role('tab', name='Стиль', exact=True).click()
            expect(page.locator('.design-preview-card')).to_have_count(len(context.request.get(args.url+'/api/templates').json()))
            page.locator('.design-preview-card').first.click()
            settings = page.get_by_role('dialog'); expect(settings).to_be_visible()
            expect(settings.get_by_role('combobox', name='Шрифт заголовков')).to_be_visible()
            page.set_viewport_size({'width': 390, 'height': 844})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
            page.screenshot(path=str(output/'design-settings-mobile.png'), full_page=True, animations='disabled')
            settings.get_by_role('button', name='Отменить', exact=True).click()
            pdf = context.request.get(args.url+f'/api/projects/{pid}/export/pdf', timeout=120000)
            assert pdf.ok and len(PdfReader(BytesIO(pdf.body())).pages) == 3
            (output/'layers-deck.pdf').write_bytes(pdf.body())
            html = context.request.get(args.url+f'/api/projects/{pid}/export/html'); assert html.ok
            exported = context.new_page(); exported.set_viewport_size({'width': 1280, 'height': 720}); exported.set_content(html.text(), wait_until='load')
            assert exported.evaluate('([x,y])=>document.elementsFromPoint(x,y).map(e=>e.closest("[data-element-id]")?.getAttribute("data-element-id")).find(Boolean)', [x,y]) == body['id']
            exported.screenshot(path=str(output/'layers-export.png')); exported.close()
            assert not errors, errors
            report = {'url': args.url, 'fixture': 'authored manual IR, no inference', 'shape_starts_behind_text': True, 'front_back_and_single_steps': True,
                'covered_object_selection': True, 'undo_redo': True, 'save_reload': True, 'html_paint_order': True, 'pdf_pages': 3,
                'gallery_settings_mobile_width': 390, 'js_errors': errors}
            (output/'design-layers-browser.json').write_text(json.dumps(report, indent=2), encoding='utf-8'); print(json.dumps(report), flush=True)
        finally:
            if pid:
                project = current()
                if project['brief']['name'] == name:
                    removed = context.request.delete(args.url+f'/api/projects/{pid}?revision={project["revision"]}'); assert removed.ok
                    assert context.request.delete(args.url+f'/api/projects/{pid}/permanent?revision={removed.json()["revision"]}').ok
            browser.close()


if __name__ == '__main__': main()
