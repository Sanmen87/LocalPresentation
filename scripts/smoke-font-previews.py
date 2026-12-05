"""Local font preview/selection, uploaded faces and dialog keyboard regression."""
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
    name = 'Font QA · '+uuid4().hex[:8]; pid = None
    fixture = Path('C:/Windows/Fonts/arial.ttf'); assert fixture.exists()
    with sync_playwright() as p:
        browser = p.chromium.launch(); context = browser.new_context(viewport={'width': 1600, 'height': 1100})
        page = context.new_page(); errors = []; page.on('pageerror', lambda error: errors.append(str(error)))
        def current(): return context.request.get(args.url+f'/api/projects/{pid}').json()
        try:
            created = context.request.post(args.url+'/api/projects', data={'name': name, 'topic': 'Authored font preview fixture', 'slide_count': 3}).json(); pid = created['id']
            deck = context.request.post(args.url+'/api/design-presets/editorial/preview', data={'design': {'include_images': False}}).json()
            deck.update(project_id=pid, title=name); deck['slides'] = deck['slides'][:3]
            saved = context.request.put(args.url+f'/api/projects/{pid}/presentation', data={'revision': created['revision'], 'presentation': deck}); assert saved.ok
            original = current()['presentation']
            title_id = next(e['id'] for e in original['slides'][0]['elements'] if e['role'] == 'title')
            page.goto(args.url+'/#'+pid, wait_until='networkidle'); page.reload(wait_until='networkidle')
            trigger = page.get_by_role('combobox', name='Шрифт', exact=True); trigger.click()
            expect(page.get_by_role('listbox', name='Шрифт', exact=True)).to_be_visible()
            sample = page.get_by_role('option', name='Georgia', exact=True).locator('.font-option-sample')
            assert 'Georgia' in sample.evaluate('e=>getComputedStyle(e).fontFamily')
            assert sample.inner_text() == original['slides'][0]['title'][:90]
            page.get_by_role('option', name='Georgia', exact=True).hover()
            assert current()['presentation'] == original
            page.screenshot(path=str(output/'font-preview-editor.png'), animations='disabled')
            trigger.press('Escape'); expect(page.get_by_role('listbox')).to_have_count(0)
            trigger.click(); page.get_by_role('searchbox', name='Найти шрифт', exact=True).fill('Courier')
            page.get_by_role('option', name='Courier New', exact=True).click()
            page.get_by_role('button', name='Отменить действие', exact=True).click()
            expect(trigger).to_have_attribute('data-font-value', '')
            page.get_by_role('button', name='Повторить действие', exact=True).click()
            page.get_by_role('button', name='Сохранить', exact=True).click()
            expect(page.get_by_role('button', name='Сохранить', exact=True)).to_be_disabled()
            changed = current()['presentation']
            assert next(e for e in changed['slides'][0]['elements'] if e['id'] == title_id)['font_family'] == 'Courier New'
            for a, b in zip(original['slides'][0]['elements'], changed['slides'][0]['elements']):
                assert {k:v for k,v in a.items() if k != 'font_family'} == {k:v for k,v in b.items() if k != 'font_family'}
            page.get_by_role('tab', name='Шрифты', exact=True).click()
            page.get_by_label('Загрузить шрифт', exact=True).set_input_files(str(fixture))
            expect(page.get_by_role('tab', name='Свойства', exact=True)).to_have_attribute('data-state', 'active')
            expect(trigger).to_have_attribute('data-font-value', __import__('re').compile('asset:'))
            fid = trigger.get_attribute('data-font-value').removeprefix('asset:'); alias = 'lps-font-'+fid.replace('-', '')
            # Undo assignment; the uploaded file stays available but is unused.
            page.get_by_role('button', name='Отменить действие', exact=True).click()
            trigger.click(); option = page.locator(f'[role=option][data-font-value="asset:{fid}"]')
            expect(option.locator('.font-option-sample')).not_to_have_text('Загрузка…', timeout=30000)
            assert option.locator('.font-option-sample').evaluate('e=>getComputedStyle(e).fontFamily').find(alias) >= 0
            assert page.evaluate('alias => [...document.fonts].some(f=>f.family===alias && f.status==="loaded")', alias)
            option.scroll_into_view_if_needed()
            page.screenshot(path=str(output/'font-preview-uploaded.png'), animations='disabled')
            option.click(); page.get_by_role('button', name='Сохранить', exact=True).click()
            expect(page.get_by_role('button', name='Сохранить', exact=True)).to_be_disabled()
            page.reload(wait_until='networkidle'); expect(trigger).to_have_attribute('data-font-value', 'asset:'+fid)
            page.get_by_role('tab', name='Стиль', exact=True).click(); page.locator('.design-preview-card').first.click()
            dialog = page.get_by_role('dialog'); font = dialog.get_by_role('combobox', name='Шрифт заголовков', exact=True)
            font.click(); expect(dialog.get_by_role('listbox', name='Шрифт заголовков')).to_be_visible()
            font.press('Escape'); expect(dialog).to_be_visible(); expect(page.get_by_role('listbox')).to_have_count(0)
            page.set_viewport_size({'width': 390, 'height': 844})
            font.click(); expect(dialog.get_by_role('listbox')).to_be_visible()
            expect(font).to_be_in_viewport()
            popup = page.locator('.font-picker-popup').bounding_box(); bounds = dialog.bounding_box()
            assert popup['x'] >= 0 and popup['x']+popup['width'] <= 391
            assert popup['y'] >= max(0, bounds['y'])-1 and popup['y']+popup['height'] <= bounds['y']+bounds['height']+1
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
            page.screenshot(path=str(output/'font-preview-settings-mobile.png'), animations='disabled')
            dialog.get_by_role('option', name='Georgia', exact=True).click(); expect(font).to_have_attribute('data-font-value', 'Georgia')
            dialog.get_by_role('button', name='Отменить', exact=True).click()
            pdf = context.request.get(args.url+f'/api/projects/{pid}/export/pdf', timeout=120000)
            assert pdf.ok and len(PdfReader(BytesIO(pdf.body())).pages) == 3
            assert not errors, errors
            report = {'url': args.url, 'fixture': 'authored manual IR, no inference', 'row_font_and_slide_sample': True, 'hover_does_not_apply': True,
                'search_and_selection': True, 'undo_redo_save_reload': True, 'unused_uploaded_font_loaded': True, 'dialog_escape_preserved': True,
                'mobile_popup_contained': True, 'pdf_pages': 3, 'js_errors': errors}
            (output/'font-previews-browser.json').write_text(json.dumps(report, indent=2), encoding='utf-8'); print(json.dumps(report), flush=True)
        finally:
            if pid:
                project = current()
                if project['brief']['name'] == name:
                    removed = context.request.delete(args.url+f'/api/projects/{pid}?revision={project["revision"]}'); assert removed.ok
                    assert context.request.delete(args.url+f'/api/projects/{pid}/permanent?revision={removed.json()["revision"]}').ok
            browser.close()


if __name__ == '__main__': main()
