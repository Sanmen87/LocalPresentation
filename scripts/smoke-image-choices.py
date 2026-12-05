"""Four persistent choices, effect previews/exports, post-save switching and style portability."""
import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import time
from uuid import uuid4

from playwright.sync_api import sync_playwright,expect
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.cache/ms-playwright'))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--url',default='http://127.0.0.1:5173');parser.add_argument('--checkpoint');parser.add_argument('--timeout',type=int,default=900000);args=parser.parse_args()
    marker=uuid4().hex[:8];name='Image choices QA · '+marker;pid=None;styles=[]
    output=ROOT/'test-results';output.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch();context=browser.new_context(viewport={'width':1600,'height':1100});page=context.new_page();errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
        def current():return context.request.get(args.url+f'/api/projects/{pid}').json()
        def save():
            page.get_by_role('button',name='Сохранить',exact=True).click();expect(page.get_by_text('Сохранено локально',exact=True)).to_be_visible();return current()
        try:
            caps=context.request.get(args.url+'/api/images/status?refresh=true').json();assert caps['connected'],caps
            assert caps['mock'] or args.checkpoint in caps['checkpoints'],'An installed real checkpoint must be selected explicitly'
            p=context.request.post(args.url+'/api/projects',data={'name':name,'topic':'Illustration choice and block framing','slide_count':3,'include_images':False}).json();pid=p['id']
            outline={'slides':[{'title':title,'purpose':'Проверка оформления','bullets':['Содержание остаётся неизменным','Иллюстрация и рамка дополняют смысл'],'notes':'Заметки сохранены','image_prompt':''} for title in ['Выбор иллюстрации','Оформление блока','Следующий шаг']]}
            response=context.request.put(args.url+f'/api/projects/{pid}/storyboard',data={'revision':p['revision'],'outline':outline});assert response.ok,response.text();p=response.json()
            response=context.request.post(args.url+f'/api/projects/{pid}/storyboard/approve',data={'revision':p['revision'],'outline':outline});assert response.ok,response.text()
            page.goto(args.url+'/#'+pid,wait_until='networkidle');page.get_by_role('button',name='Создать дизайн',exact=True).click();expect(page.locator('.editable-canvas')).to_be_visible(timeout=60000)
            page.get_by_role('button',name='Добавить блок',exact=True).click();page.get_by_role('button',name='Блок изображения с промптом',exact=True).click()
            page.get_by_role('textbox',name='Промпт для изображения',exact=True).fill('Editorial illustration of a small green plant beside an open notebook, warm cream background, clean composition, no letters, no watermark')
            page.get_by_role('button',name='Полароид',exact=True).click()
            p=save();image=next(el for el in p['presentation']['slides'][0]['elements'] if el['kind']=='image');iid=image['id'];sid=p['presentation']['slides'][0]['id']
            original_text=[[el['text'] for el in slide['elements'] if el['kind']=='text'] for slide in p['presentation']['slides']]
            page.get_by_role('button',name='Создать изображение',exact=True).click();dialog=page.get_by_role('dialog',name='Изображение для слайда',exact=True)
            dialog.get_by_role('combobox',name='Количество вариантов',exact=True).select_option('4')
            if args.checkpoint:dialog.get_by_role('combobox',name='Модель ComfyUI',exact=True).select_option(args.checkpoint)
            dialog.get_by_role('combobox',name='Бюджет ресурсов',exact=True).select_option('conservative')
            dialog.get_by_text('Дополнительные параметры',exact=True).click();dialog.get_by_role('spinbutton',name='Шаги',exact=True).fill('16');dialog.get_by_role('spinbutton',name='Seed (пусто — случайный)',exact=True).fill('12345')
            dialog.get_by_role('button',name='Создать изображение',exact=True).click()
            deadline=time.monotonic()+args.timeout/1000;partial_seen=False
            while time.monotonic()<deadline:
                rows=context.request.get(args.url+f'/api/projects/{pid}/image-tasks').json();task=rows[0] if rows else None
                if task:
                    partial_seen=partial_seen or 0<task.get('completed_variants',0)<4
                    if task['status'] not in ('queued','running'):break
                time.sleep(.25)
            assert task and task['status']=='completed',task
            (output/'image-choices-last-task.json').write_text(json.dumps(task,ensure_ascii=False,indent=2),encoding='utf-8')
            choices=task['result']['variants'];assert len(choices)==4 and task['completed_variants']==4
            assert [choice['patch']['image_generation']['seed'] for choice in choices]==[12345,12346,12347,12348]
            assert len({choice['asset']['id'] for choice in choices})==4
            expect(dialog.locator('.image-variant')).to_have_count(4,timeout=30000)
            dialog.get_by_role('button',name='Вариант 3',exact=True).click();expect(dialog.locator('.image-selected-preview')).to_have_attribute('data-selected-variant','3')
            assert not page.locator(f'.canvas-stage [data-element-id="{iid}"]').get_attribute('data-asset-id')
            dialog.locator('.image-choices').scroll_into_view_if_needed();page.screenshot(path=str(output/'image-choices-gallery.png'))
            dialog.get_by_role('button',name='Закрыть',exact=True).last.click();page.reload(wait_until='networkidle')
            page.locator(f'.canvas-stage [data-element-id="{iid}"]').click();page.get_by_role('button',name='Создать изображение',exact=True).click();dialog=page.get_by_role('dialog',name='Изображение для слайда',exact=True)
            expect(dialog.locator('.image-variant')).to_have_count(4)
            dialog.get_by_role('button',name='Вариант 3',exact=True).click();dialog.get_by_role('button',name='Применить к блоку',exact=True).click()
            canvas=page.locator(f'.canvas-stage [data-element-id="{iid}"]');expect(canvas).to_have_attribute('data-asset-id',choices[2]['asset']['id'])
            page.get_by_role('button',name='Отменить действие',exact=True).click();assert not canvas.get_attribute('data-asset-id')
            page.get_by_role('button',name='Повторить действие',exact=True).click();save();page.reload(wait_until='networkidle')
            page.locator(f'.canvas-stage [data-element-id="{iid}"]').click()
            page.get_by_text('Настроить эффект',exact=True).click();page.get_by_role('spinbutton',name='Скругление углов',exact=True).fill('18');page.get_by_label('Цвет рамки',exact=True).fill('#faf3e2')
            page.get_by_role('button',name='Создать изображение',exact=True).click();dialog=page.get_by_role('dialog',name='Изображение для слайда',exact=True)
            expect(dialog.get_by_role('button',name='Вариант 3',exact=True)).to_have_attribute('aria-pressed','true')
            dialog.get_by_role('button',name='Вариант 4',exact=True).click();expect(dialog.get_by_role('button',name='Применить к блоку',exact=True)).to_be_enabled();dialog.get_by_role('button',name='Применить к блоку',exact=True).click()
            p=save();selected=next(el for el in p['presentation']['slides'][0]['elements'] if el['id']==iid)
            assert selected['asset_id']==choices[3]['asset']['id'] and selected['effects']['frame_color'].lower()=='#faf3e2' and selected['radius']==18
            page.reload(wait_until='networkidle');page.locator(f'.canvas-stage [data-element-id="{iid}"]').click()
            client_style=page.locator(f'.canvas-stage [data-element-id="{iid}"]').evaluate('(el)=>{const s=getComputedStyle(el);return {padding:s.padding,borderRadius:s.borderRadius,boxShadow:s.boxShadow,background:s.backgroundColor}}')
            html=context.request.get(args.url+f'/api/projects/{pid}/export/html');assert html.ok
            export_page=context.new_page();export_page.set_content(html.text(),wait_until='load')
            export_style=export_page.locator(f'[data-element-id="{iid}"]').evaluate('(el)=>{const s=getComputedStyle(el);return {padding:s.padding,borderRadius:s.borderRadius,boxShadow:s.boxShadow,background:s.backgroundColor}}')
            assert client_style==export_style,(client_style,export_style)
            assert selected['effects']['frame']=='polaroid' and client_style['boxShadow']!='none'
            export_page.screenshot(path=str(output/'image-choices-export.png'));export_page.close()
            pdf=context.request.get(args.url+f'/api/projects/{pid}/export/pdf',timeout=120000);assert pdf.ok and len(PdfReader(BytesIO(pdf.body())).pages)==3;(output/'image-choices-effects.pdf').write_bytes(pdf.body())
            assert [[el['text'] for el in slide['elements'] if el['kind']=='text'] for slide in p['presentation']['slides']]==original_text and p['storyboard']['outline']==outline
            style=context.request.post(args.url+f'/api/projects/{pid}/templates',data={'revision':p['revision'],'presentation':p['presentation'],'name':'Framed choices QA · '+marker,'content_slide_id':p['presentation']['slides'][1]['id']});assert style.ok,style.text();styles.append(style.json())
            package=context.request.get(args.url+f'/api/templates/{styles[-1]["id"]}/package').json();block=next(item for item in package['spec']['cover']['elements'] if item['element']['kind']=='image');assert block['element']['effects']==selected['effects'] and block['element']['asset_id'] is None
            imported=context.request.post(args.url+'/api/templates/import',data=package);assert imported.ok,imported.text();styles.append(imported.json())
            page.set_viewport_size({'width':390,'height':844});page.get_by_role('button',name='Создать изображение',exact=True).click();dialog=page.get_by_role('dialog',name='Изображение для слайда',exact=True);expect(dialog.locator('.image-variant')).to_have_count(4)
            dialog.locator('.image-choices').scroll_into_view_if_needed();page.screenshot(path=str(output/'image-choices-mobile.png'))
            bounds=dialog.bounding_box();assert bounds and bounds['x']>=0 and bounds['x']+bounds['width']<=391 and page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert not errors,errors
            report={'url':args.url,'provider':caps['provider'],'mock':caps['mock'],'variants':4,'distinct_seeds':True,'partial_progress':partial_seen,'persistent_gallery':True,'preview_before_apply':True,'undo_redo':True,'switch_after_save':True,'effects_survive_switch':True,'client_export_style_match':True,'template_package_effects':True,'approved_text_unchanged':True,'pdf_pages':3,'mobile_width':390,'js_errors':errors}
            (output/'image-choices-browser.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False),flush=True)
        except Exception:
            page.screenshot(path=str(output/'image-choices-failure.png'),full_page=True);(output/'image-choices-failure.txt').write_text(page.locator('body').aria_snapshot(),encoding='utf-8');raise
        finally:
            for style in styles:
                response=context.request.delete(args.url+f'/api/templates/{style["id"]}?revision={style["revision"]}');assert response.ok,response.text()
            if pid:
                for task in context.request.get(args.url+f'/api/projects/{pid}/image-tasks').json():
                    if task['status'] in ('queued','running') or task.get('remote_unconfirmed'):context.request.post(args.url+f'/api/projects/{pid}/image-tasks/{task["id"]}/cancel')
                p=current();assert p['brief']['name']==name
                response=context.request.delete(args.url+f'/api/projects/{pid}?revision={p["revision"]}');assert response.ok,response.text()
                response=context.request.delete(args.url+f'/api/projects/{pid}/permanent?revision={response.json()["revision"]}');assert response.ok,response.text()
            browser.close()


if __name__=='__main__':main()
