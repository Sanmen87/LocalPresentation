"""Real built React UI over isolated FastAPI TestClient transport. No live backend writes."""
from pathlib import Path
import argparse
import json
import shutil
import time
from urllib.parse import urlsplit

from fastapi.staticfiles import StaticFiles
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright, expect
from app.core import Settings
from app.main import create_app
from creative_atlas import save, ROOT


def geometry(page, selector):
    return page.locator(selector).evaluate_all("""nodes => nodes.map(n => [
        n.localName,n.getAttribute('points').trim(),n.getAttribute('fill'),n.getAttribute('stroke'),
        n.getAttribute('stroke-width'),Number(n.parentElement.getAttribute('opacity'))])""")


def main(atlas,out):
    out.mkdir(parents=True)
    owned = out/'qa'
    shutil.copytree(atlas/'owned-store',owned)
    app = create_app(Settings(data_dir=owned,provider='mock',image_provider='mock',api_token='',
                              experimental_images=False))
    app.mount('/',StaticFiles(directory=ROOT/'frontend/dist',html=True))
    errors = []
    results = []
    with TestClient(app) as client, sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={'width':1580,'height':1040})
        page.set_default_timeout(6500)
        page.on('pageerror',lambda e: errors.append(str(e)))

        def transport(route):
            r = route.request
            url = urlsplit(r.url)
            assert url.netloc=='127.0.0.1:8080'
            reply = client.request(r.method,url.path+('?' + url.query if url.query else ''),
                content=r.post_data_buffer,headers={k:v for k,v in r.headers.items() if k in ('content-type','origin')})
            if reply.status_code>=400:
                errors.append([url.path,reply.status_code,reply.text[:400]])
            route.fulfill(status=reply.status_code,body=reply.content,
                          content_type=reply.headers.get('content-type','application/octet-stream'))
        page.route('**/*',transport)
        for key,index in [('lesson',0),('rollout',1),('media',3),('offer',1),('system',1)]:
            if not (atlas/key).exists():
                continue
            path = atlas/key/str(index)
            deck = json.loads((path/'native.json').read_text(encoding='utf8'))
            pid = deck['project_id']
            project = '/api/projects/'+pid
            rev = client.get(project).raise_for_status().json()['revision']
            payload = dict(revision=rev,presentation=deck)
            client.put(project+'/presentation',json=payload).raise_for_status()
            assert client.put(project+'/presentation',json=payload).status_code==409
            html = client.get(project+'/export/html').raise_for_status().text
            sel = 'svg[viewBox="0 0 1000 1000"] > *'
            # Avoid nested Playwright managers when reading the exported HTML.
            view = browser.new_page(java_script_enabled=False)
            view.set_content(html)
            expected = geometry(view,sel)
            view.close()
            page.goto('about:blank')
            start = time.perf_counter()
            page.goto('http://127.0.0.1:8080/#'+pid)
            page.wait_for_selector('.canvas-stage svg[viewBox="0 0 1000 1000"]')
            load = time.perf_counter()-start
            assert expected and geometry(page,'.canvas-stage '+sel)==expected
            page.screenshot(path=str(out/f'{key}.png'),full_page=True)
            data = dict(case=key,seconds_to_vector=load,paths_equal=len(expected),stale_revision_rejected=True)
            if key=='lesson':
                e = [e for e in deck['slides'][0]['elements'] if e.get('vector')][-1]
                box = page.locator('.canvas-stage [data-element-id="'+e['id']+'"]')
                bounds = box.bounding_box()
                x,y = bounds['x']+bounds['width']/2,bounds['y']+bounds['height']/2
                page.mouse.click(x,y)
                expect(box).to_have_attribute('aria-pressed','true')
                page.mouse.move(x,y)
                page.mouse.down()
                start = time.perf_counter()
                page.mouse.move(x-18,y+9,steps=12)
                page.mouse.up()
                moved = box.evaluate('e=>parseFloat(e.style.left)')
                data['drag_12_events_seconds'] = time.perf_counter()-start
                assert moved<e['x']
                page.keyboard.press('Control+z')
                page.wait_for_function('(x)=>Math.abs(parseFloat(document.querySelector(\'.canvas-stage [aria-pressed=true]\').style.left)-x)<.02',arg=e['x'])
                page.keyboard.press('Control+y')
                expect(box).to_have_attribute('aria-pressed','true')
                handle = page.locator('.canvas-stage .resize-handle')
                handle.press('ArrowLeft')
                assert abs(box.evaluate('e=>parseFloat(e.style.width)')-e['width']+1)<.02
                page.locator('.object-layer-controls button.icon-button').last.click()
                opacity = page.get_by_label('Непрозрачность')
                opacity.press('ArrowLeft')
                page.get_by_role('button',name='Сохранить',exact=True).click()
                page.wait_for_load_state('networkidle')
                page.reload(wait_until='networkidle')
                result = client.get(project).json()['presentation']
                saved = next(o for o in result['slides'][0]['elements'] if o['id']==e['id'])
                assert saved['vector']['contours']==e['vector']['contours']
                assert saved['vector']['opacity']<e['vector']['opacity'] and saved['z_index']>e['z_index']
                assert abs(saved['x']-moved)<.02 and abs(saved['width']-e['width']+1)<.02
                assert saved['protection']['style'] and saved['protection']['layout']
                assert geometry(page,'.canvas-stage '+sel)!=expected
                save(out/'saved.json',result)
                data['verified'] = ['hit','selection','drag','undo','redo','resize','layer','opacity','save','reload','protection']
            results.append(data)
            save(out/'editor.json',dict(results=results,errors=errors))
        browser.close()
    assert not errors,errors


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('atlas',type=Path)
    parser.add_argument('out',type=Path)
    args = parser.parse_args()
    main(args.atlas,args.out)
