"""Passive adapters -> local Vision -> profile -> design -> portable style roundtrip."""
import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import time
from uuid import uuid4
import zipfile

from playwright.sync_api import sync_playwright,expect
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.cache/ms-playwright'))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--url',default='http://127.0.0.1:5173');args=parser.parse_args()
    marker=uuid4().hex[:8];name='Phase 2 QA · '+marker;style_name='Portable QA · '+marker
    output=ROOT/'test-results';folder=output/('phase2-adapters-'+marker);folder.mkdir(parents=True,exist_ok=True)
    (folder/'reference.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720"><rect width="1280" height="720" fill="#E7EDF6"/><rect x="72" y="72" width="120" height="8" fill="#385B9D"/><text x="72" y="190" font-size="54">Reference style</text></svg>',encoding='utf-8')
    (folder/'reference.html').write_text('<style>body{background:#F7F1E8;color:#40342B;font-family:Georgia}.slide{padding:72px}h1{font-size:56px}.card{background:#E8DBC9;padding:36px;border-radius:20px}</style><main class="slide"><h1>Визуальный референс</h1><div class="card">Крупный заголовок, ясная композиция и спокойная палитра.</div></main><script>window.UNTRUSTED_SCRIPT_EXECUTED=true</script>',encoding='utf-8')
    (folder/'reference.css').write_text('body{background:#E7F2ED;color:#244534;font-family:Arial}.card{background:#D8E9DB;border-radius:24px}',encoding='utf-8')
    with zipfile.ZipFile(folder/'reference.pptx','w') as archive:
        archive.writestr('[Content_Types].xml','<Types/>')
        archive.writestr('ppt/presentation.xml','<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:sldSz cx="12192000" cy="6858000"/></p:presentation>')
        archive.writestr('ppt/slides/slide1.xml','<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><p:cSld><p:spTree><p:sp><p:spPr><a:xfrm><a:off x="600000" y="600000"/><a:ext cx="10800000" cy="5500000"/></a:xfrm><a:solidFill><a:srgbClr val="E9EDF7"/></a:solidFill></p:spPr><p:txBody><a:p><a:r><a:rPr sz="3200"/><a:t>PowerPoint reference</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>')
    pid=None;owned_styles=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch();context=browser.new_context(viewport={'width':1600,'height':1100},accept_downloads=True);page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        def current():return context.request.get(args.url+f'/api/projects/{pid}').json()
        try:
            p=context.request.post(args.url+'/api/projects',data={'name':name,'topic':'Passive references and portable style verification','slide_count':3,'include_images':False}).json();pid=p['id']
            outline={'slides':[{'title':title,'purpose':'Проверка фазы 2','bullets':['Сохраняем утверждённые формулировки','Оформляем содержание в выбранном стиле'],'notes':'','image_prompt':''} for title in ['Проверка референсов','Применение профиля','Перенос оформления']]}
            p=context.request.put(args.url+f'/api/projects/{pid}/storyboard',data={'revision':p['revision'],'outline':outline}).json()
            response=context.request.post(args.url+f'/api/projects/{pid}/storyboard/approve',data={'revision':p['revision'],'outline':outline});assert response.ok,response.text()
            page.goto(args.url+'/#'+pid,wait_until='networkidle');page.get_by_role('button',name='Материалы и референсы',exact=True).click()
            dialog=page.get_by_role('dialog',name='Материалы и референсы',exact=True)
            dialog.locator('input[type=file]').set_input_files([str(folder/f'reference.{ext}') for ext in ('svg','html','css','pptx')])
            cards=dialog.locator('.reference-card');expect(cards).to_have_count(4,timeout=120000);expect(cards.locator('img')).to_have_count(4,timeout=30000)
            assert current()['brief']['source_text']=='' and not page.evaluate('!!window.UNTRUSTED_SCRIPT_EXECUTED')
            html_card=cards.filter(has=page.get_by_role('heading',name='reference.html',exact=True))
            html_card.get_by_role('button',name='Анализ выбранной страницы',exact=True).click()
            expect(html_card.get_by_role('button',name='Повторить анализ',exact=True)).to_be_visible(timeout=360000)
            files=context.request.get(args.url+f'/api/projects/{pid}/files').json();row=next(r for r in files if r['name']=='reference.html')
            p=current();cached=context.request.post(args.url+f'/api/projects/{pid}/files/{row["id"]}/analyze',data={'revision':p['revision'],'page':1}).json();assert cached['cached']
            dialog.get_by_role('tab',name='Профиль стиля',exact=True).click();dialog.get_by_role('button',name='Собрать из референсов',exact=True).click()
            expect(dialog.get_by_role('button',name='Сохранить профиль',exact=True)).to_be_visible(timeout=30000)
            dialog.get_by_role('button',name='Сохранить профиль',exact=True).click()
            expect(dialog.get_by_role('button',name='Сохранить профиль',exact=True)).to_be_enabled(timeout=30000)
            assert current()['style_profile']['evidence'][0]['reference_id']==row['id']
            page.screenshot(path=str(output/'phase2-profile.png'))
            dialog.get_by_role('button',name='Закрыть',exact=True).click();page.get_by_role('button',name='Создать дизайн',exact=True).click()
            expect(page.locator('.editable-canvas')).to_be_visible(timeout=60000)
            p=current();assert p['storyboard']['outline']==outline and p['presentation']['generation']['style_profile_run_id']
            pdf=context.request.get(args.url+f'/api/projects/{pid}/export/pdf',timeout=120000);assert pdf.ok and len(PdfReader(BytesIO(pdf.body())).pages)==3
            (output/'phase2-complete.pdf').write_bytes(pdf.body())
            result=context.request.post(args.url+f'/api/projects/{pid}/templates',data={'revision':p['revision'],'presentation':p['presentation'],'name':style_name,'content_slide_id':p['presentation']['slides'][1]['id']});assert result.ok,result.text()
            style=result.json();owned_styles.append(style)
            page.reload(wait_until='networkidle')
            page.get_by_role('button',name='Шаблоны',exact=True).click();library=page.get_by_role('dialog',name='Шаблоны',exact=True)
            library.locator('.template-search input').fill(style_name)
            with page.expect_download() as downloaded:library.get_by_role('button',name=f'Скачать шаблон JSON: {style_name}',exact=True).click()
            package_path=folder/'style.lps-template.json';downloaded.value.save_as(str(package_path));package=json.loads(package_path.read_text(encoding='utf-8'))
            assert package['spec']['style_profile']['evidence'][0]['sha256']==row['sha256']
            package['name']=style_name+' Imported';package_path.write_text(json.dumps(package,ensure_ascii=False),encoding='utf-8')
            library.locator('input[type=file]').set_input_files(str(package_path))
            expect(library.get_by_role('heading',name=package['name'],exact=True)).to_be_visible(timeout=30000)
            imported=next(r for r in context.request.get(args.url+'/api/templates').json() if r['name']==package['name']);owned_styles.append(imported)
            manifest=context.request.get(args.url+f'/api/templates/{imported["id"]}/manifest').json();assert manifest['style_profile']['evidence'][0]['sha256']==row['sha256']
            page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
            page.screenshot(path=str(output/'phase2-portable-mobile.png'))
            assert not errors,errors
            report={'url':args.url,'passive_formats':['SVG','HTML','CSS','PPTX'],'previews':4,'vision_provider':row['analysis']['provider'],'vision_cached':True,'profile_applied':True,'text_unchanged':True,'portable_template_provenance':True,'pdf_pages':3,'mobile_width':390,'js_errors':errors}
            (output/'phase2-complete-browser.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report),flush=True)
        finally:
            for style in owned_styles:assert context.request.delete(args.url+f'/api/templates/{style["id"]}?revision={style["revision"]}').ok
            if pid:
                for run in context.request.get(args.url+f'/api/projects/{pid}/runs').json():
                    if run['status'] in ('queued','running'):context.request.post(args.url+f'/api/runs/{run["id"]}/cancel')
                p=current()
                if p['brief']['name']==name:
                    removed=context.request.delete(args.url+f'/api/projects/{pid}?revision={p["revision"]}');assert removed.ok
                    assert context.request.delete(args.url+f'/api/projects/{pid}/permanent?revision={removed.json()["revision"]}').ok
            browser.close()


if __name__=='__main__':main()
