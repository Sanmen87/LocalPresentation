"""Real web controls/preview check using an isolated, removable owned QA fixture."""
import json,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.cache/ms-playwright'))

def main():
    out=ROOT/'test-results/image-engine-v2/web-live';state=json.loads((out/'state.json').read_text());source_id=state['project_id']
    with sync_playwright() as pw:
        browser=pw.chromium.launch();context=browser.new_context(viewport={'width':1600,'height':1100});page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        p=context.request.get('http://127.0.0.1:8080/api/projects/'+source_id).json();assert p['brief']['name']=='QA Qwen Live Web Engine'
        image=next(e for e in p['presentation']['slides'][0]['elements'] if e['kind']=='image')
        # The source QA project may be running a 24-image task. A separate owned
        # preview avoids bypassing the editor's deliberate active-run edit guard.
        raw=context.request.get(f'http://127.0.0.1:8080/api/projects/{source_id}/assets/images/{image["asset_id"]}').body()
        response=context.request.post('http://127.0.0.1:8080/api/projects',data={'name':'QA Qwen Web Controls','topic':'Read-only browser preview','slide_count':1,'style':'midnight'});assert response.ok
        target=response.json();pid=target['id']
        response=context.request.post(f'http://127.0.0.1:8080/api/projects/{pid}/assets/images?revision={target["revision"]}&name=qwen-preview.png',data=raw,headers={'Content-Type':'image/png'});assert response.ok
        asset=response.json();deck=p['presentation'];deck['project_id']=pid
        next(e for e in deck['slides'][0]['elements'] if e['kind']=='image')['asset_id']=asset['id']
        response=context.request.put(f'http://127.0.0.1:8080/api/projects/{pid}/presentation',data={'revision':target['revision'],'presentation':deck});assert response.ok
        page.goto('http://127.0.0.1:8080/#'+pid,wait_until='networkidle')
        page.locator('.canvas-stage [data-element-id="'+image['id']+'"]').click()
        page.get_by_role('button',name='Создать изображение',exact=True).click()
        dialog=page.get_by_role('dialog',name='Изображение для слайда',exact=True)
        if dialog.locator('details.image-generation-config').get_attribute('open') is None:dialog.locator('details.image-generation-config > summary').click()
        expect(dialog.get_by_label('Генератор изображений')).to_have_value('qwen-image21-turbo',timeout=30000)
        expect(dialog.get_by_text('Qwen Research License',exact=True)).to_be_visible()
        if image.get('image_media',{}).get('purpose')=='transparent_cutout':expect(dialog.get_by_label('Назначение изображения')).to_have_value('transparent_cutout')
        assert dialog.get_by_label('CFG',exact=True).count()==0
        assert dialog.get_by_label('Что исключить',exact=True).count()==0
        page.screenshot(path=str(out/'qwen-default-web.png'),full_page=True)
        dialog.get_by_role('button',name='Закрыть',exact=True).last.click()
        page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        page.screenshot(path=str(out/'qwen-mobile.png'),full_page=True)
        assert not errors,errors
        (out/'browser-verification.json').write_text(json.dumps(dict(default_qwen=True,research_license_visible=True,no_incompatible_sdxl_controls=True,mobile_width=390,console_errors=errors,user_projects_read_only=True,owned_preview_fixture=True),indent=2),encoding='utf-8')
        current=context.request.get('http://127.0.0.1:8080/api/projects/'+pid).json();assert current['brief']['name']=='QA Qwen Web Controls'
        trashed=context.request.delete(f'http://127.0.0.1:8080/api/projects/{pid}?revision={current["revision"]}');assert trashed.ok
        response=context.request.delete(f'http://127.0.0.1:8080/api/projects/{pid}/permanent?revision={trashed.json()["revision"]}');assert response.ok
        context.close();browser.close();print('Actual web Qwen default, controls, image preview and mobile layout passed; exact owned preview fixture removed')

if __name__=='__main__':main()
