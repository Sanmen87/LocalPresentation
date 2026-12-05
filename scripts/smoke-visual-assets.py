"""Read-only actual image/native/editor/export/font checks on owned QA decks."""
import argparse,json,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.cache/ms-playwright'))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--url',default='http://127.0.0.1:8080');ap.add_argument('--root',type=Path,default=ROOT/'test-results/visual-assets-v1');ap.add_argument('--cases',nargs='+',default=['educational','technical','corporate']);args=ap.parse_args()
    state=json.loads((args.root/'real-state.json').read_text(encoding='utf-8'));out=args.root/'browser';out.mkdir(exist_ok=True);results=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch();ctx=browser.new_context(viewport={'width':1600,'height':1100});page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        for key in args.cases:
            entry=state['cases'][key];assert entry['completed'];pid=entry['project_id'];response=ctx.request.get(args.url+'/api/projects/'+pid);assert response.ok;project=response.json();assert project['brief']['name']==entry['name']
            deck=project['presentation'];folder=out/key;folder.mkdir(exist_ok=True);print('Inspecting '+key,flush=True)
            page.goto('about:blank');page.goto(args.url+'/#'+pid,wait_until='networkidle');expect(page.get_by_role('heading',name=entry['name'],exact=True)).to_be_visible(timeout=30000)
            page.locator('.workflow-steps button').nth(2).click();canvas=page.locator('.editable-canvas');expect(canvas).to_be_visible(timeout=30000)
            report=page.locator('.visual-report');resources=report.locator('section[aria-label="Визуальные ресурсы"]');expect(resources).to_be_attached(timeout=30000);report.evaluate('e=>e.open=true');resources.screenshot(path=str(folder/'resources.png'));report.evaluate('e=>e.open=false')
            cdp=ctx.new_cdp_session(page);cdp.send('DOM.enable');cdp.send('CSS.enable');slides=[]
            for i,slide in enumerate(deck['slides']):
                thumb=page.locator('.slide-thumb').nth(i);expect(thumb).to_have_attribute('aria-label',f'Слайд {i+1}: {slide["title"]}');thumb.click();expect(canvas).to_have_attribute('aria-label',slide['title']);page.evaluate('document.fonts.ready')
                for img in canvas.locator('[data-kind=image] img').all():
                    expect(img).to_have_js_property('complete',True);assert img.evaluate('e=>e.naturalWidth>0')
                    assert img.evaluate('e=>getComputedStyle(e).objectFit') in ('contain','cover')
                image_count=sum(e['kind']=='image' and bool(e.get('asset_id')) for e in slide['elements']);expect(canvas.locator('[data-kind=image] img')).to_have_count(image_count)
                overflow=canvas.locator('[data-kind=text]').evaluate_all('els=>els.filter(e=>e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1).map(e=>e.dataset.elementId)');assert not overflow,(key,i,overflow)
                assert canvas.locator('[data-kind=icon] svg').count()==sum(e['kind']=='icon' for e in slide['elements'])
                doc=cdp.send('DOM.getDocument')['root']['nodeId']
                for e in slide['elements']:
                    if e['kind']!='text':continue
                    node=cdp.send('DOM.querySelector',{'nodeId':doc,'selector':f'.editable-canvas [data-element-id="{e["id"]}"]'})['nodeId']
                    fonts=cdp.send('CSS.getPlatformFontsForNode',{'nodeId':node})['fonts'];assert all(f['isCustomFont'] for f in fonts if f['glyphCount']),fonts
                canvas.screenshot(path=str(folder/f'slide-{i+1:02d}.png'));slides.append(dict(position=i+1,images=image_count,embedded_fonts=True,no_text_overflow=True))
            page.reload(wait_until='networkidle');current=ctx.request.get(args.url+'/api/projects/'+pid).json();assert current==project
            expect(page.locator('.visual-report section[aria-label="Визуальные ресурсы"]')).to_be_attached();page.locator('.visual-report').evaluate('e=>e.open=true');page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(folder/'mobile.png'),full_page=True);assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1');page.set_viewport_size({'width':1600,'height':1100})
            results.append(dict(case=key,slides=slides,read_only=True,mobile_width=390))
        assert not errors,errors
        (out/'report.json').write_text(json.dumps(dict(cases=results,console_errors=errors),indent=2),encoding='utf-8');browser.close();print('Actual visual-assets editor/report/mobile checks passed')

if __name__=='__main__':main()
