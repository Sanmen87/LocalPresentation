"""Browser acceptance of frame editing, persistence, pixel/export parity and crop."""
import argparse
from io import BytesIO
import json
import os
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import sync_playwright,expect
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.cache/ms-playwright'))
STYLE="""el=>{const s=getComputedStyle(el);return Object.fromEntries(['padding','border','borderRadius','boxShadow','background','transform','filter','clipPath','isolation','overflow','backgroundImage','backgroundSize'].map(k=>[k,k==='border'&&parseFloat(s.borderWidth)===0?'none':s[k]]))}"""


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--url',default='http://127.0.0.1:5173');args=ap.parse_args()
    out=ROOT/'test-results';name='Photo frames QA · '+uuid4().hex[:8];pid=None;styles=[]
    catalog=json.loads((ROOT/'backend/app/photo_frame_catalog.json').read_text(encoding='utf-8'))
    with sync_playwright() as pw:
        browser=pw.chromium.launch();ctx=browser.new_context(viewport={'width':1600,'height':1100});page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        def api(method,path,**kw):
            r=ctx.request.fetch(args.url+'/api'+path,method=method,**kw);assert r.ok,r.text();return r.json()
        def current():return api('GET',f'/projects/{pid}')
        def save():
            button=page.get_by_role('button',name='Сохранить',exact=True)
            if button.is_enabled():button.click()
            expect(page.get_by_text('Сохранено локально',exact=True)).to_be_visible();return current()
        try:
            p=api('POST','/projects',data={'name':name,'topic':'Frames and captions','slide_count':3})
            pid=p['id'];outline={'slides':[{'title':t,'purpose':'Проверка','bullets':['Сохраняем утверждённый текст'],'notes':'Заметки','image_prompt':''} for t in ['Фотографии','Оформление','Следующий шаг']]}
            p=api('PUT',f'/projects/{pid}/storyboard',data={'revision':p['revision'],'outline':outline})
            api('POST',f'/projects/{pid}/storyboard/approve',data={'revision':p['revision'],'outline':outline})
            page.goto(args.url+'/#'+pid,wait_until='networkidle');page.get_by_role('button',name='Создать дизайн',exact=True).click();expect(page.locator('.editable-canvas')).to_be_visible(timeout=60000)
            page.get_by_role('button',name='Добавить блок',exact=True).click();page.get_by_role('button',name='Блок изображения с промптом',exact=True).click();p=save()
            el=next(e for e in p['presentation']['slides'][0]['elements'] if e['kind']=='image');iid=el['id']
            asset=api('POST',f'/projects/{pid}/assets/images?revision={p["revision"]}&name=Existing%20QA%20photo',data=(out/'image-generated-comfyui.jpg').read_bytes(),headers={'Content-Type':'image/jpeg'})
            el['asset_id']=asset['id'];el.update(x=760,y=230,width=400,height=300)
            p=api('PUT',f'/projects/{pid}/presentation',data={'revision':p['revision'],'presentation':p['presentation']})
            page.reload(wait_until='networkidle');selector=f'.editable-canvas [data-element-id="{iid}"]';page.get_by_role('combobox',name='Выбранный элемент',exact=True).select_option(iid)
            for row in catalog:
                page.get_by_role('button',name=row['name_ru'],exact=True).click();p=save()
                before=page.locator(selector).evaluate(STYLE)
                html=ctx.request.get(args.url+f'/api/projects/{pid}/export/html');assert html.ok
                ep=ctx.new_page();ep.set_content(html.text(),wait_until='load')
                after=ep.locator(f'[data-element-id="{iid}"]').evaluate(STYLE)
                assert before==after,(row['id'],before,after)
                for layer in ['image-content','effect-layer']:
                    a=page.locator(selector+' .'+layer).evaluate_all('(es,f)=>es.map(e=>('+STYLE+')(e))',None)
                    b=ep.locator(f'[data-element-id="{iid}"] .{layer}').evaluate_all('(es,f)=>es.map(e=>('+STYLE+')(e))',None)
                    assert a==b,(row['id'],layer,a,b)
                ep.close()
            page.get_by_role('button',name='Круглый портрет',exact=True).click();page.get_by_role('spinbutton',name='Ширина',exact=True).fill('280')
            expect(page.get_by_role('spinbutton',name='Высота',exact=True)).to_have_value('280')
            handle=page.get_by_role('button',name='Изменить размер элемента',exact=True);handle.focus();handle.press('ArrowRight')
            expect(page.get_by_role('spinbutton',name='Ширина',exact=True)).to_have_value('281');expect(page.get_by_role('spinbutton',name='Высота',exact=True)).to_have_value('281')
            box=handle.bounding_box();page.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2);page.mouse.down();page.mouse.move(box['x']+40,box['y']+24,steps=4);page.mouse.up()
            assert page.get_by_role('spinbutton',name='Ширина',exact=True).input_value()==page.get_by_role('spinbutton',name='Высота',exact=True).input_value()
            page.get_by_role('button',name='Полароид',exact=True).click();page.get_by_text('Настроить эффект',exact=True).click()
            page.get_by_role('textbox',name='Подпись к фото',exact=True).fill('Команда проекта, 2026');page.get_by_role('spinbutton',name='Наклон фото',exact=True).fill('-3')
            p=save();page.reload(wait_until='networkidle');page.get_by_role('combobox',name='Выбранный элемент',exact=True).select_option(iid);expect(page.locator(selector+' .effect-caption')).to_have_text('Команда проекта, 2026')
            page.get_by_role('button',name='Без оформления',exact=True).click();page.get_by_role('button',name='Отменить действие',exact=True).click();expect(page.locator(selector+' .effect-caption')).to_have_text('Команда проекта, 2026')
            p=current();style=api('POST',f'/projects/{pid}/templates',data={'revision':p['revision'],'presentation':p['presentation'],'name':name,'content_slide_id':p['presentation']['slides'][1]['id']});styles.append(style)
            package=api('GET',f'/templates/{style["id"]}/package');block=next(e['element'] for e in package['spec']['cover']['elements'] if e['element']['kind']=='image')
            assert block['effects']['frame']=='polaroid' and block['effects']['caption']=='' and block['asset_id'] is None
            pdf=ctx.request.get(args.url+f'/api/projects/{pid}/export/pdf',timeout=120000);assert pdf.ok
            assert len(PdfReader(BytesIO(pdf.body())).pages)==3;(out/'photo-frames-editor.pdf').write_bytes(pdf.body())
            page.screenshot(path=str(out/'photo-frames-editor.png'))
            page.set_viewport_size({'width':390,'height':844});page.locator('.photo-frame-category').scroll_into_view_if_needed();page.screenshot(path=str(out/'photo-frames-mobile.png'))
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert current()['storyboard']['outline']==outline and not errors,errors
            report={'styles':17,'client_export_parity':True,'caption_save_reload':True,'undo':True,'template_caption_removed':True,'circle_numeric_keyboard_pointer':True,'pdf_pages':3,'mobile_width':390,'js_errors':errors}
            (out/'photo-frames-browser.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
        except Exception:
            page.screenshot(path=str(out/'photo-frames-failure.png'),full_page=True);(out/'photo-frames-failure.txt').write_text(page.locator('body').aria_snapshot(),encoding='utf-8');raise
        finally:
            for style in styles:api('DELETE',f'/templates/{style["id"]}?revision={style["revision"]}')
            if pid:
                p=current();assert p['brief']['name']==name
                p=api('DELETE',f'/projects/{pid}?revision={p["revision"]}');api('DELETE',f'/projects/{pid}/permanent?revision={p["revision"]}')
            browser.close()


if __name__=='__main__':main()
