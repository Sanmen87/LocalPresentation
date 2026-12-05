"""Browse forty styles and apply a curated family without any inference."""
import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import time
from uuid import uuid4

from playwright.sync_api import sync_playwright, expect
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.cache/ms-playwright'))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--url',default='http://127.0.0.1:5173');args=parser.parse_args()
    name='Curated catalog QA · '+uuid4().hex[:8];pid=None
    output=ROOT/'test-results';output.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch();context=browser.new_context(viewport={'width':1600,'height':1100});page=context.new_page()
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        def current(): return context.request.get(args.url+f'/api/projects/{pid}').json()
        try:
            rows=context.request.get(args.url+'/api/templates').json();assert len(rows)==40
            curated=[r for r in rows if r['catalog_collection']=='curated'];assert len(curated)==20
            ids=[r['id'] for r in rows];new_ids=[r['id'] for r in curated]
            page.goto(args.url,wait_until='networkidle');page.get_by_role('button',name='Шаблоны',exact=True).click()
            page.locator('.catalog-show-all').click()
            cards=page.locator('.template-library-card');expect(cards).to_have_count(40)
            assert cards.evaluate_all('els=>els.map(e=>e.dataset.templateId)')==ids
            expect(cards.first).to_contain_text('Новая подборка')
            page.screenshot(path=str(output/'curated-library.png'))
            page.locator('.template-search input').fill('Ателье');expect(cards).to_have_count(1)
            expect(cards.first).to_contain_text('Ателье · Пространство')
            page.get_by_role('dialog').get_by_role('button',name='Закрыть',exact=True).click()
            p=context.request.post(args.url+'/api/projects',data={'name':name,'topic':'Manual curated template verification','slide_count':3,'include_images':False}).json();pid=p['id']
            outline={'slides':[{'title':title,'purpose':'Проверка оформления','bullets':['Сохраняем утверждённые формулировки','Выбираем оформление и проверяем результат'],'notes':'','image_prompt':''} for title in ['Проверяем новый стиль','Содержание без повторной генерации','Следующий шаг']]}
            p=context.request.put(args.url+f'/api/projects/{pid}/storyboard',data={'revision':p['revision'],'outline':outline}).json()
            r=context.request.post(args.url+f'/api/projects/{pid}/storyboard/approve',data={'revision':p['revision'],'outline':outline});assert r.ok,r.text()
            page.goto(args.url+'/#'+pid,wait_until='networkidle');page.reload(wait_until='networkidle')
            tiles=page.locator('.design-preview-card');expect(tiles).to_have_count(44)
            order=tiles.evaluate_all('els=>els.map(e=>e.dataset.designId)')
            assert order[0]=='custom' and order[1:21]==new_ids and order[-3:]==['editorial','midnight','botanical']
            page.get_by_role('button',name='Технологии и AI',exact=True).click()
            expect(tiles).to_have_count(len([r for r in rows if r['category']=='technology']))
            page.locator('.design-gallery-search input').fill('Терминал');expect(tiles).to_have_count(1);tiles.first.click()
            settings=page.get_by_role('dialog');settings.get_by_role('combobox',name='Цветовой вариант',exact=True).select_option('warm')
            settings.get_by_role('combobox',name='Шрифт заголовков',exact=True).click()
            settings.get_by_role('option',name='Georgia',exact=True).click()
            page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
            page.screenshot(path=str(output/'curated-settings-mobile.png'))
            settings.get_by_role('button',name='Использовать оформление',exact=True).click()
            page.set_viewport_size({'width':1600,'height':1100});page.get_by_role('button',name='Создать дизайн',exact=True).click()
            deadline=time.monotonic()+60
            while time.monotonic()<deadline:
                runs=context.request.get(args.url+f'/api/projects/{pid}/runs').json()
                if runs and runs[0]['status'] not in ('queued','running'):break
                page.wait_for_timeout(200)
            assert runs[0]['status']=='completed',runs[0]
            expect(page.locator('.editable-canvas')).to_be_visible(timeout=15000)
            p=current();assert p['storyboard']['outline']==outline
            assert p['presentation']['theme']['background']=='#FFF8F0'
            assert all(e['font_family']=='Georgia' for s in p['presentation']['slides'] for e in s['elements'] if e['role']=='title')
            pdf=context.request.get(args.url+f'/api/projects/{pid}/export/pdf',timeout=120000);assert pdf.ok
            assert len(PdfReader(BytesIO(pdf.body())).pages)==3;(output/'curated-browser.pdf').write_bytes(pdf.body())
            assert not context.request.get(args.url+f'/api/projects/{pid}/layout-check').json()['issues']
            page.screenshot(path=str(output/'curated-editor.png'))
            page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
            assert not errors,errors
            result={'url':args.url,'templates':40,'curated':20,'classic_at_bottom':15,'library_and_picker_order_match':True,'search_and_topics':True,'palette_and_font_override':True,'text_unchanged':True,'pdf_pages':3,'mobile_width':390,'inference':False,'js_errors':errors}
            (output/'curated-browser.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result),flush=True)
        finally:
            if pid:
                p=current()
                if p['brief']['name']==name:
                    for run in context.request.get(args.url+f'/api/projects/{pid}/runs').json():
                        if run['status'] in ('queued','running'):context.request.post(args.url+f'/api/runs/{run["id"]}/cancel')
                    p=current();r=context.request.delete(args.url+f'/api/projects/{pid}?revision={p["revision"]}');assert r.ok
                    assert context.request.delete(args.url+f'/api/projects/{pid}/permanent?revision={r.json()["revision"]}').ok
            browser.close()


if __name__=='__main__':main()
