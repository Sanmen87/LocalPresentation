"""Import only owned QA assets, verify all slides/real faces, edit/undo/export.

No inference or image-generation endpoint is called. The owned project is removed.
"""
import argparse,json,os,sys
from collections import Counter
from pathlib import Path
from io import BytesIO
from uuid import uuid4
from playwright.sync_api import sync_playwright,expect
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from app.db import Store
from app.fonts import FontStore
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.cache/ms-playwright'))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--url',default='http://127.0.0.1:8080');ap.add_argument('--fixture',type=Path,default=ROOT/'test-results/art-direction-v1');args=ap.parse_args()
    out=args.fixture/'editor';out.mkdir(exist_ok=True);data=json.loads((args.fixture/'technical/presentation-ir.json').read_text(encoding='utf-8'));source=Store(ROOT/'test-results/typography-v2/store')
    fonts=FontStore(source);owner=data['project_id'];name='QA art direction editor '+uuid4().hex[:8];pid=None
    with sync_playwright() as pw:
        browser=pw.chromium.launch();ctx=browser.new_context(viewport={'width':1600,'height':1100});page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        def api(method,path,**kw):
            r=ctx.request.fetch(args.url+'/api'+path,method=method,**kw);assert r.ok,r.text();return r.json()
        def current():return api('GET',f'/projects/{pid}')
        try:
            p=api('POST','/projects',data={'name':name,'topic':'Owned typography visual acceptance','slide_count':len(data['slides'])});pid=p['id'];mapping={};manifest=json.loads(data['generation']['font_manifest'])
            for fid,info in manifest.items():
                asset=api('POST',f'/projects/{pid}/assets/fonts?revision={p["revision"]}&name=OwnedQA.woff2',data=fonts.get(owner,fid),headers={'Content-Type':'font/woff2'});mapping[fid]=asset
            data['project_id']=pid
            if data['theme'].get('font_asset_id'):data['theme']['font_asset_id']=mapping[data['theme']['font_asset_id']]['id']
            data['generation']['font_manifest']=json.dumps({mapping[fid]['id']:{**info,**mapping[fid]} for fid,info in manifest.items()})
            raw=(ROOT/'test-results/design-tools-palette-image.jpg').read_bytes();asset=api('POST',f'/projects/{pid}/assets/images?revision={p["revision"]}&name=OwnedQA.jpg',data=raw,headers={'Content-Type':'image/jpeg'})
            for s in data['slides']:
                for e in s['elements']:
                    if e.get('font_asset_id'):e['font_asset_id']=mapping[e['font_asset_id']]['id']
                    if e.get('asset_id'):e['asset_id']=asset['id']
            p=api('PUT',f'/projects/{pid}/presentation',data={'revision':p['revision'],'presentation':data});original=p['presentation']
            inventory=Counter(e['text'] for s in original['slides'] for e in s['elements'] if e['kind']=='text');checks=[]
            page.goto(args.url+'/#'+pid,wait_until='networkidle');canvas=page.locator('.editable-canvas');expect(canvas).to_be_visible(timeout=30000)
            cdp=ctx.new_cdp_session(page);cdp.send('DOM.enable');cdp.send('CSS.enable')
            for i,s in enumerate(data['slides']):
                page.get_by_role('button',name=f'Слайд {i+1}: {s["title"]}',exact=True).click();page.evaluate('document.fonts.ready')
                rows=canvas.locator('[data-kind=text]').evaluate_all("""els=>els.map(e=>({id:e.dataset.elementId,overflow:e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1,size:parseFloat(getComputedStyle(e).fontSize),weight:getComputedStyle(e).fontWeight}))""")
                assert not any(e['overflow'] for e in rows),(i,rows)
                document=cdp.send('DOM.getDocument')['root']['nodeId'];audit=[]
                for e in s['elements']:
                    if e['kind']!='text':continue
                    node=cdp.send('DOM.querySelector',{'nodeId':document,'selector':f'.editable-canvas [data-element-id="{e["id"]}"]'})['nodeId']
                    used=cdp.send('CSS.getPlatformFontsForNode',{'nodeId':node})['fonts'];assert all(f['isCustomFont'] for f in used if f['glyphCount']),used;audit+=used
                assert canvas.locator('[data-kind=icon] svg').count()==sum(e['kind']=='icon' for e in s['elements'])
                canvas.screenshot(path=str(out/f'slide-{i+1:02d}.png'));checks.append({'slide':i+1,'text':rows,'fonts':audit})
            index=8;s=data['slides'][index];page.get_by_role('button',name=f'Слайд {index+1}: {s["title"]}',exact=True).click()
            page.get_by_role('textbox',name='Фрагмент для выделения',exact=True).fill('ответ')
            page.get_by_role('button',name='Выделить фрагмент',exact=True).click()
            page.get_by_role('button',name='Отменить действие',exact=True).click();page.get_by_role('button',name='Повторить действие',exact=True).click()
            page.get_by_role('button',name='Сохранить',exact=True).click();expect(page.get_by_text('Сохранено локально',exact=True)).to_be_visible()
            saved=current()['presentation'];title=next(e for e in saved['slides'][index]['elements'] if e['kind']=='text' and e['role']=='title');assert title['text_style']['spans'][0]['text']=='ответ'
            page.reload(wait_until='networkidle');expect(canvas).to_be_visible();assert current()['presentation']==saved
            assert inventory==Counter(e['text'] for s in saved['slides'] for e in s['elements'] if e['kind']=='text')
            pdf=ctx.request.get(args.url+f'/api/projects/{pid}/export/pdf',timeout=120000);assert pdf.ok;reader=PdfReader(BytesIO(pdf.body()));assert len(reader.pages)==len(data['slides']);(out/'editor-export.pdf').write_bytes(pdf.body())
            icon_index=next(i for i,s in enumerate(data['slides']) if any(e['kind']=='icon' for e in s['elements']))
            target=data['slides'][icon_index];icon=next(e for e in target['elements'] if e['kind']=='icon')
            page.get_by_role('button',name=f'Слайд {icon_index+1}: {target["title"]}',exact=True).click()
            canvas.locator(f'[data-element-id="{icon["id"]}"]').click()
            page.get_by_role('spinbutton',name='Толщина линии',exact=True).fill('3')
            page.get_by_role('button',name='Отменить действие',exact=True).click();page.get_by_role('button',name='Повторить действие',exact=True).click()
            page.get_by_role('button',name='Сохранить',exact=True).click();expect(page.get_by_text('Сохранено локально',exact=True)).to_be_visible()
            actual=next(e for e in current()['presentation']['slides'][icon_index]['elements'] if e['id']==icon['id']);assert actual['stroke_width']==3
            page.reload(wait_until='networkidle');expect(canvas).to_be_visible()
            assert Counter(e['text'] for sl in current()['presentation']['slides'] for e in sl['elements'] if e['kind']=='text')==inventory
            page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(out/'mobile.png'));assert page.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors
            result={'slides':len(data['slides']),'all_native_text_fonts_embedded':True,'text_unchanged':True,'highlight_undo_redo_save_reload':True,'native_icon_edit_undo_save_reload':True,'pdf_pages':len(reader.pages),'mobile_width':390,'console_errors':errors,'checks':checks}
            (out/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in result.items() if k!='checks'}))
        except Exception:
            page.screenshot(path=str(out/'failure.png'),full_page=True);(out/'failure.txt').write_text(page.locator('body').aria_snapshot(),encoding='utf-8');raise
        finally:
            if pid:
                p=current();assert p['brief']['name']==name;p=api('DELETE',f'/projects/{pid}?revision={p["revision"]}');api('DELETE',f'/projects/{pid}/permanent?revision={p["revision"]}')
            browser.close();source.engine.dispose()


if __name__=='__main__':main()
