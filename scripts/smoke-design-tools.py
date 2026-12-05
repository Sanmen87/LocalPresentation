"""Hybrid media UI and draft-only tool editing; removes only its own QA project."""
import argparse,json,os,time
from io import BytesIO
from pathlib import Path
from uuid import uuid4
from collections import Counter
from playwright.sync_api import sync_playwright,expect
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.cache/ms-playwright'))

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--url',default='http://127.0.0.1:5173');args=ap.parse_args();out=ROOT/'test-results';pid=None;name='Design tools browser QA '+uuid4().hex[:8]
 with sync_playwright() as pw:
  browser=pw.chromium.launch();ctx=browser.new_context(viewport={'width':1600,'height':1100});page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  def api(method,path,**kw):
   r=ctx.request.fetch(args.url+'/api'+path,method=method,**kw);assert r.ok,r.text();return r.json()
  def current():return api('GET',f'/projects/{pid}')
  def save():
   page.get_by_role('button',name='Сохранить',exact=True).click();expect(page.get_by_text('Сохранено локально',exact=True)).to_be_visible();return current()
  try:
   health=api('GET','/health');assert health['mock'],'This scripted browser scenario requires the isolated MOCK app; use the real five-slide pilot on production'
   p=api('POST','/projects',data={'name':name,'topic':'Hybrid media and tools','slide_count':3});pid=p['id']
   outline={'slides':[{'title':t,'purpose':'QA','bullets':['Сохраняем первый утверждённый тезис','Сохраняем второй утверждённый тезис'],'notes':'Заметки сохранены','image_prompt':''} for t in ['Принцип работы VPN','Варианты оборудования','Подписка vs API']]}
   p=api('PUT',f'/projects/{pid}/storyboard',data={'revision':p['revision'],'outline':outline});p=api('POST',f'/projects/{pid}/storyboard/approve',data={'revision':p['revision'],'outline':outline})
   page.goto(args.url+'/#'+pid,wait_until='networkidle');page.get_by_role('checkbox',name='Смысловой дизайн от LLM',exact=True).check()
   page.get_by_role('combobox',name='Изображения в смысловом дизайне',exact=True).select_option('required');page.get_by_text('Настроить изображения по слайдам',exact=True).click()
   page.get_by_role('combobox',name='3. Подписка vs API',exact=True).select_option('off')
   page.get_by_role('button',name='Создать дизайн',exact=True).click();expect(page.locator('.editable-canvas')).to_be_visible(timeout=90000)
   p=current();assert p['presentation']['generation']['visual_version']=='3'
   assert [sum(e['kind']=='image' for e in s['elements']) for s in p['presentation']['slides']]==[1,1,0]
   original=p['presentation'];before_text=Counter(e['text'] for s in original['slides'] for e in s['elements'] if e['kind']=='text')
   page.get_by_role('button',name='Слайд 3: Подписка vs API',exact=True).click()
   page.get_by_role('button',name='Перегенерировать слайд',exact=True).click();dialog=page.get_by_role('dialog',name='Перегенерировать слайд',exact=True)
   expect(dialog.get_by_role('combobox',name='Режим редактирования')).to_have_value('tools')
   dialog.get_by_role('textbox').fill('Добавь фото и перекомпонуй, сохрани весь текст')
   dialog.get_by_role('button',name='Предложить вариант',exact=True).click();expect(dialog.get_by_role('button',name='Применить вариант',exact=True)).to_be_visible(timeout=90000)
   assert current()['presentation']==original
   dialog.get_by_text('Шаги редактирования',exact=True).click();page.screenshot(path=str(out/'design-tools-proposal.png'))
   dialog.get_by_role('button',name='Применить вариант',exact=True).click();expect(page.locator('.editable-canvas [data-kind=image]')).to_have_count(1)
   page.get_by_role('button',name='Отменить действие',exact=True).click();expect(page.locator('.editable-canvas [data-kind=image]')).to_have_count(0)
   page.get_by_role('button',name='Повторить действие',exact=True).click();p=save();page.reload(wait_until='networkidle')
   page.get_by_role('button',name='Слайд 3: Подписка vs API',exact=True).click();image=next(e for e in p['presentation']['slides'][2]['elements'] if e['kind']=='image')
   page.get_by_role('combobox',name='Выбранный элемент',exact=True).select_option(image['id']);page.get_by_role('button',name='Создать изображение',exact=True).click();d=page.get_by_role('dialog',name='Изображение для слайда',exact=True)
   expect(d.get_by_role('combobox',name='Цвет и настроение изображения')).to_have_value('template');d.get_by_role('combobox',name='Количество вариантов').select_option('1')
   d.get_by_role('combobox',name='Бюджет ресурсов').select_option('conservative');d.get_by_role('button',name='Создать изображение',exact=True).click()
   expect(d.get_by_role('button',name='Применить к блоку',exact=True)).to_be_visible(timeout=60000)
   task=api('GET',f'/projects/{pid}/image-tasks')[0];generation=task['result']['patch']['image_generation']
   assert generation['effective_prompt'].startswith(generation['prompt']) and 'Presentation art direction' in generation['effective_prompt'] and generation['palette_profile_sha256']
   d.get_by_role('button',name='Применить к блоку',exact=True).click();p=save()
   assert Counter(e['text'] for s in p['presentation']['slides'] for e in s['elements'] if e['kind']=='text')==before_text
   assert p['storyboard']['outline']==outline
   pdf=ctx.request.get(args.url+f'/api/projects/{pid}/export/pdf',timeout=120000);assert pdf.ok;assert len(PdfReader(BytesIO(pdf.body())).pages)==3;(out/'design-tools-browser.pdf').write_bytes(pdf.body())
   page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(out/'design-tools-mobile.png'));assert page.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors
   report={'url':args.url,'mock':True,'hybrid_image_counts':[1,1,0],'tool_preview_apply_undo_reload':True,'palette_effective_prompt':True,'text_unchanged':True,'pdf_pages':3,'mobile_width':390,'js_errors':errors};(out/'design-tools-browser.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
  except Exception:
   page.screenshot(path=str(out/'design-tools-browser-failure.png'),full_page=True);(out/'design-tools-browser-failure.txt').write_text(page.locator('body').aria_snapshot(),encoding='utf-8');raise
  finally:
   if pid:
    p=current();assert p['brief']['name']==name;p=api('DELETE',f'/projects/{pid}?revision={p["revision"]}');api('DELETE',f'/projects/{pid}/permanent?revision={p["revision"]}')
   browser.close()
if __name__=='__main__':main()
