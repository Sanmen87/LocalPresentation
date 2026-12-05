"""All authored families in the real editor, native save/undo/reload and PDF.

Creates/removes only its own QA project. Makes no model/image generation calls.
First run check-composition-pilot.py --mode atlas --image <existing QA JPEG>.
"""
import argparse,json,os
from collections import Counter
from io import BytesIO
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import sync_playwright,expect
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.cache/ms-playwright'))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--url',default='http://127.0.0.1:8080');ap.add_argument('--image',type=Path,required=True);args=ap.parse_args()
    out=ROOT/'test-results/composition-v2/editor';out.mkdir(parents=True,exist_ok=True)
    atlas=json.loads((out.parent/'atlas/presentation.json').read_text(encoding='utf-8'));name='QA composition editor '+uuid4().hex[:8];pid=None
    with sync_playwright() as pw:
        browser=pw.chromium.launch();ctx=browser.new_context(viewport={'width':1600,'height':1100});page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        def api(method,path,**kwargs):
            r=ctx.request.fetch(args.url+'/api'+path,method=method,**kwargs);assert r.ok,r.text();return r.json()
        def current():return api('GET',f'/projects/{pid}')
        try:
            p=api('POST','/projects',data={'name':name,'topic':'Authored composition editor QA','slide_count':14});pid=p['id']
            asset=api('POST',f'/projects/{pid}/assets/images?revision={p["revision"]}&name=ExistingQA.jpg',data=args.image.read_bytes(),headers={'Content-Type':'image/jpeg'})
            atlas['project_id']=pid
            for slide in atlas['slides']:
                for e in slide['elements']:
                    if e['kind']=='image':e['asset_id']=asset['id']
            p=api('PUT',f'/projects/{pid}/presentation',data={'revision':current()['revision'],'presentation':atlas})
            original=p['presentation'];inventory=Counter(e['text'] for s in original['slides'] for e in s['elements'] if e['kind']=='text')
            page.goto(args.url+'/#'+pid,wait_until='networkidle');canvas=page.locator('.editable-canvas');expect(canvas).to_be_visible(timeout=30000)
            for i,slide in enumerate(atlas['slides']):
                page.get_by_role('button',name=f'Слайд {i+1}: {slide["title"]}',exact=True).click()
                expect(canvas.locator('[data-kind=text]')).to_have_count(sum(e['kind']=='text' for e in slide['elements']))
                canvas.screenshot(path=str(out/f'{i+1:02d}-{slide["composition"]["layout_family"]}.png'))
            # One reversible native edit. Group/composition metadata survives undo,
            # redo, authoritative save and a full reload.
            page.get_by_role('button',name=f'Слайд 9: {atlas["slides"][8]["title"]}',exact=True).click()
            target=next(e for e in atlas['slides'][8]['elements'] if e['kind']=='text' and e['role']=='body')
            page.get_by_role('combobox',name='Выбранный элемент',exact=True).select_option(target['id'])
            # Use a geometry edit through the existing keyboard canvas controls.
            box=canvas.locator(f'[data-element-id="{target["id"]}"]');box.click(position={'x':6,'y':6});page.keyboard.press('ArrowDown')
            page.get_by_role('button',name='Отменить действие',exact=True).click();page.get_by_role('button',name='Повторить действие',exact=True).click()
            page.get_by_role('button',name='Сохранить',exact=True).click();expect(page.get_by_text('Сохранено локально',exact=True)).to_be_visible()
            saved=current()['presentation'];page.reload(wait_until='networkidle');expect(canvas).to_be_visible()
            assert current()['presentation']==saved
            assert inventory==Counter(e['text'] for s in saved['slides'] for e in s['elements'] if e['kind']=='text')
            for a,b in zip(original['slides'],saved['slides']):
                assert a['composition']==b['composition']
                assert {(e['id'],e.get('group_id'),e.get('shape_purpose'),e.get('connector_from'),e.get('connector_to')) for e in a['elements']}=={(e['id'],e.get('group_id'),e.get('shape_purpose'),e.get('connector_from'),e.get('connector_to')) for e in b['elements']}
            pdf=ctx.request.get(args.url+f'/api/projects/{pid}/export/pdf',timeout=120000);assert pdf.ok
            assert len(PdfReader(BytesIO(pdf.body())).pages)==14;(out/'editor-export.pdf').write_bytes(pdf.body())
            page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(out/'mobile.png'));assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert not errors
            result={'families_rendered':14,'pdf_pages':14,'text_unchanged':True,'groups_connections_preserved':True,'undo_redo_save_reload':True,'mobile_width':390,'js_errors':errors,'model_calls':0}
            (out/'report.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result))
        except Exception:
            page.screenshot(path=str(out/'failure.png'),full_page=True);(out/'failure.txt').write_text(page.locator('body').aria_snapshot(),encoding='utf-8');raise
        finally:
            if pid:
                p=current();assert p['brief']['name']==name
                p=api('DELETE',f'/projects/{pid}?revision={p["revision"]}');api('DELETE',f'/projects/{pid}/permanent?revision={p["revision"]}')
            browser.close()


if __name__=='__main__':main()
