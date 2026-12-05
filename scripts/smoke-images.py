"""Owned fixture: image proposal -> apply/undo -> save/reload -> PDF and img2img."""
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
    parser=argparse.ArgumentParser();parser.add_argument('--url',default='http://127.0.0.1:5173');parser.add_argument('--checkpoint');parser.add_argument('--timeout',type=int,default=300000);args=parser.parse_args()
    marker=uuid4().hex[:8];name='Image QA · '+marker;output=ROOT/'test-results';output.mkdir(exist_ok=True);pid=None
    with sync_playwright() as pw:
        browser=pw.chromium.launch();context=browser.new_context(viewport={'width':1600,'height':1100});page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        def current():return context.request.get(args.url+f'/api/projects/{pid}').json()
        def wait_new_image(previous):
            deadline=time.monotonic()+args.timeout/1000
            while time.monotonic()<deadline:
                rows=context.request.get(args.url+f'/api/projects/{pid}/image-tasks').json()
                task=next((row for row in rows if row['id'] not in previous),None)
                if task and task['status'] not in ('queued','running'):
                    (output/'image-last-task.json').write_text(json.dumps(task,ensure_ascii=False,indent=2),encoding='utf-8')
                    assert task['status']=='completed',task
                    return task
                time.sleep(.5)
            raise AssertionError('Image task deadline exceeded')
        try:
            caps=context.request.get(args.url+'/api/images/status').json()
            assert caps['connected'],caps
            assert caps['mock'] or args.checkpoint in caps['checkpoints'],'Pass an installed checkpoint explicitly for real inference'
            p=context.request.post(args.url+'/api/projects',data={'name':name,'topic':'Illustrations for a local presentation','slide_count':3,'include_images':False}).json();pid=p['id']
            outline={'slides':[{'title':title,'purpose':'Проверка картинок','bullets':['Сохраняем утверждённые формулировки','Изображение дополняет содержание'],'notes':'Заметки сохранены','image_prompt':''} for title in ['Иллюстрация к теме','Подтверждённый текст','Следующий шаг']]}
            r=context.request.put(args.url+f'/api/projects/{pid}/storyboard',data={'revision':p['revision'],'outline':outline});assert r.ok,r.text();p=r.json()
            r=context.request.post(args.url+f'/api/projects/{pid}/storyboard/approve',data={'revision':p['revision'],'outline':outline});assert r.ok,r.text()
            page.goto(args.url+'/#'+pid,wait_until='networkidle');page.get_by_role('button',name='Создать дизайн',exact=True).click();expect(page.locator('.editable-canvas')).to_be_visible(timeout=60000)
            page.get_by_role('button',name='Добавить блок',exact=True).click();page.get_by_role('button',name='Блок изображения с промптом',exact=True).click()
            page.get_by_role('textbox',name='Промпт для изображения',exact=True).fill('Editorial illustration of a small green plant growing beside a notebook, warm cream background, clean composition, no text, no letters')
            page.get_by_role('button',name='Сохранить',exact=True).click();expect(page.get_by_text('Сохранено локально',exact=True)).to_be_visible()
            before=current();source_text=[[el['text'] for el in s['elements'] if el['kind']=='text'] for s in before['presentation']['slides']]
            image=next(el for el in before['presentation']['slides'][0]['elements'] if el['kind']=='image');image_id=image['id']
            page.get_by_role('button',name='Создать изображение',exact=True).click();dialog=page.get_by_role('dialog',name='Изображение для слайда',exact=True)
            if dialog.locator('.image-generation-config').get_attribute('open') is None:dialog.locator('.image-generation-config > summary').click()
            if args.checkpoint:dialog.get_by_role('combobox',name='Модель ComfyUI',exact=True).select_option(args.checkpoint)
            dialog.get_by_role('combobox',name='Бюджет ресурсов',exact=True).select_option('conservative')
            dialog.get_by_text('Дополнительные параметры',exact=True).click();dialog.get_by_role('spinbutton',name='Шаги',exact=True).fill('6' if caps['mock'] else '16');dialog.get_by_role('spinbutton',name='Seed (пусто — случайный)',exact=True).fill('12345')
            dialog.get_by_role('button',name='Создать изображение',exact=True).click()
            task=wait_new_image(set())
            expect(dialog.locator('.image-task-progress strong')).to_have_text('Готово',timeout=30000)
            expect(dialog.get_by_role('button',name='Применить к блоку',exact=True)).to_be_enabled(timeout=30000)
            assert not page.locator(f'.canvas-stage [data-element-id="{image_id}"]').get_attribute('data-asset-id')
            asset=context.request.get(args.url+f'/api/projects/{pid}/assets/images/{task["result"]["asset"]["id"]}');assert asset.ok
            extension='jpg' if task['result']['asset']['media_type']=='image/jpeg' else 'png'
            (output/f'image-generated-{caps["provider"]}.{extension}').write_bytes(asset.body())
            assert task['result']['patch']['image_generation']['seed']==12345
            # A reload before apply proves that completed jobs are persistent proposals.
            dialog.get_by_role('button',name='Закрыть',exact=True).last.click();page.reload(wait_until='networkidle')
            page.locator(f'.canvas-stage [data-element-id="{image_id}"]').click()
            page.get_by_role('button',name='Создать изображение',exact=True).click();dialog=page.get_by_role('dialog',name='Изображение для слайда',exact=True)
            dialog.get_by_text('Сохранённые задачи',exact=False).click();dialog.get_by_role('button',name='Показать',exact=True).first.click()
            expect(dialog.get_by_role('button',name='Применить к блоку',exact=True)).to_be_enabled();page.screenshot(path=str(output/'image-proposal.png'))
            dialog.get_by_role('button',name='Применить к блоку',exact=True).click();expect(dialog).not_to_be_visible()
            canvas=page.locator(f'.canvas-stage [data-element-id="{image_id}"]');expect(canvas).to_have_attribute('data-asset-id',task['result']['asset']['id'])
            page.get_by_role('button',name='Отменить действие',exact=True).click();assert not canvas.get_attribute('data-asset-id')
            page.get_by_role('button',name='Повторить действие',exact=True).click();expect(canvas).to_have_attribute('data-asset-id',task['result']['asset']['id'])
            page.get_by_role('button',name='Сохранить',exact=True).click();expect(page.get_by_text('Сохранено локально',exact=True)).to_be_visible()
            page.reload(wait_until='networkidle');p=current();assert [[el['text'] for el in s['elements'] if el['kind']=='text'] for s in p['presentation']['slides']]==source_text
            assert p['storyboard']['outline']==outline
            saved=next(el for el in p['presentation']['slides'][0]['elements'] if el['id']==image_id);assert saved['image_generation']['provider']==caps['provider']
            page.locator(f'.canvas-stage [data-element-id="{image_id}"]').click();page.get_by_role('textbox',name='Промпт для изображения',exact=True).fill(saved['image_prompt']+' different lighting')
            expect(page.get_by_text('Описание изменилось. Текущая картинка создана по прежнему промпту.',exact=True)).to_be_visible()
            page.get_by_role('button',name='Отменить действие',exact=True).click()
            pdf=context.request.get(args.url+f'/api/projects/{pid}/export/pdf',timeout=120000);assert pdf.ok and len(PdfReader(BytesIO(pdf.body())).pages)==3;(output/'image-generation.pdf').write_bytes(pdf.body())
            page.get_by_role('button',name='Создать изображение',exact=True).click();dialog=page.get_by_role('dialog',name='Изображение для слайда',exact=True)
            if dialog.locator('.image-generation-config').get_attribute('open') is None:dialog.locator('.image-generation-config > summary').click()
            if args.checkpoint:dialog.get_by_role('combobox',name='Модель ComfyUI',exact=True).select_option(args.checkpoint)
            dialog.get_by_role('combobox',name='Режим',exact=True).select_option('img2img');dialog.get_by_role('combobox',name='Бюджет ресурсов',exact=True).select_option('conservative')
            previous={row['id'] for row in context.request.get(args.url+f'/api/projects/{pid}/image-tasks').json()}
            dialog.get_by_role('button',name='Создать изображение',exact=True).click();second=wait_new_image(previous)
            expect(dialog.locator('.image-task-progress strong')).to_have_text('Готово',timeout=30000)
            assert second['result']['patch']['image_generation']['workflow']=='img2img.v1'
            assert second['result']['patch']['image_generation']['source_asset_id']==saved['asset_id']
            # Leave this second proposal unapplied. Existing deck remains byte-for-byte unchanged.
            assert current()['presentation']==p['presentation']
            page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(output/'image-generation-mobile.png'))
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            bounds=dialog.bounding_box();assert bounds and bounds['x']>=0 and bounds['x']+bounds['width']<=391
            assert not errors,errors
            report={'url':args.url,'provider':caps['provider'],'mock':caps['mock'],'proposal_only':True,'persisted_before_apply':True,'undo_redo':True,'unchanged_text':True,'img2img':True,'pdf_pages':3,'mobile_width':390,'js_errors':errors}
            (output/'images-browser.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False),flush=True)
        except Exception:
            page.screenshot(path=str(output/'images-failure.png'),full_page=True)
            (output/'images-failure.txt').write_text(page.locator('body').aria_snapshot(),encoding='utf-8')
            raise
        finally:
            if pid:
                for task in context.request.get(args.url+f'/api/projects/{pid}/image-tasks').json():
                    if task['status'] in ('queued','running'):context.request.post(args.url+f'/api/projects/{pid}/image-tasks/{task["id"]}/cancel')
                p=current();assert p['brief']['name']==name
                deleted=context.request.delete(args.url+f'/api/projects/{pid}?revision={p["revision"]}');assert deleted.ok,deleted.text()
                removed=context.request.delete(args.url+f'/api/projects/{pid}/permanent?revision={deleted.json()["revision"]}');assert removed.ok,removed.text()
            browser.close()


if __name__=='__main__':main()
