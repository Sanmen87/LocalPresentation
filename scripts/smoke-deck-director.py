"""Read-only inspection of owned actual Director projects; no generation calls."""
import argparse,json,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(Path(__file__).resolve().parents[1]/'.cache/ms-playwright'))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--url',default='http://127.0.0.1:8080');ap.add_argument('--fixture',type=Path,default=Path('test-results/deck-director-v1'));args=ap.parse_args()
    state=json.loads((args.fixture/'real-state.json').read_text(encoding='utf-8'));out=args.fixture/'browser';out.mkdir(exist_ok=True)
    results=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch();ctx=browser.new_context(viewport={'width':1600,'height':1100});page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        for key in [k for k in ('educational','technical','corporate','unseen','unseen_final') if k+'/candidate' in state['cases']]:
            entry=state['cases'][key+'/candidate'];pid=entry['project_id']
            response=ctx.request.get(args.url+'/api/projects/'+pid);assert response.ok;project=response.json();assert project['brief']['name']==entry['name']
            deck=project['presentation'];folder=out/key;folder.mkdir(exist_ok=True)
            print('Inspecting '+key,flush=True)
            page.goto('about:blank')
            page.goto(args.url+'/#'+pid,wait_until='networkidle');page.locator('.workflow-steps button').nth(2).click();canvas=page.locator('.editable-canvas');expect(canvas).to_be_visible(timeout=30000)
            # Completed-run hydration refreshes project/run queries and may remount
            # this details element. Wait for the actual report before opening it.
            expect(page.locator('.visual-report section[aria-label="Визуальный сценарий"]')).to_be_attached(timeout=30000)
            page.locator('.visual-report').evaluate('e=>e.open=true');expect(page.get_by_role('heading',name='Визуальный сценарий',exact=True)).to_be_visible()
            scenario=page.locator('section[aria-label="Визуальный сценарий"]');assert scenario.locator('ol > li').count()==len(deck['slides'])
            scenario.screenshot(path=str(folder/'scenario.png'));page.locator('.visual-report > summary').click()
            cdp=ctx.new_cdp_session(page);cdp.send('DOM.enable');cdp.send('CSS.enable');checks=[]
            for i,slide in enumerate(deck['slides']):
                thumb=page.locator('.slide-thumb').nth(i);expect(thumb).to_have_attribute('aria-label',f'Слайд {i+1}: {slide["title"]}');thumb.click();page.evaluate('document.fonts.ready')
                rows=canvas.locator('[data-kind=text]').evaluate_all('els=>els.map(e=>({id:e.dataset.elementId,overflow:e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1}))')
                assert not any(r['overflow'] for r in rows),(key,i,rows)
                icons=sum(e['kind']=='icon' for e in slide['elements']);assert canvas.locator('[data-kind=icon] svg').count()==icons
                doc=cdp.send('DOM.getDocument')['root']['nodeId'];audit=[]
                for e in slide['elements']:
                    if e['kind']!='text':continue
                    node=cdp.send('DOM.querySelector',{'nodeId':doc,'selector':f'.editable-canvas [data-element-id="{e["id"]}"]'})['nodeId']
                    fonts=cdp.send('CSS.getPlatformFontsForNode',{'nodeId':node})['fonts'];assert all(f['isCustomFont'] for f in fonts if f['glyphCount']),fonts;audit.extend(fonts)
                canvas.screenshot(path=str(folder/f'slide-{i+1:02d}.png'));checks.append(dict(slide_position=i+1,fonts_embedded=True,icons=icons,text_overflow=False))
            page.locator('.workflow-steps button').nth(1).click();checkbox=page.get_by_label('Глобальный визуальный сценарий',exact=True);expect(checkbox).to_be_checked()
            page.get_by_text('Зафиксировать композиции отдельных слайдов',exact=True).click();expect(page.get_by_label('Композиция слайда 1',exact=True)).to_be_visible();page.screenshot(path=str(folder/'design-options.png'),full_page=True)
            page.reload(wait_until='networkidle');current=ctx.request.get(args.url+'/api/projects/'+pid).json();assert current==project
            page.set_viewport_size({'width':390,'height':844});expect(page.locator('.visual-report section')).to_be_attached();page.locator('.visual-report').evaluate('e=>e.open=true');page.screenshot(path=str(folder/'mobile.png'),full_page=True);assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1');page.set_viewport_size({'width':1600,'height':1100})
            results.append(dict(case=key,slides=checks,scenario_visible=True,opt_in_restored=True,read_only=True,mobile_width=390))
        assert not errors,errors
        (out/'report.json').write_text(json.dumps(dict(cases=results,console_errors=errors),ensure_ascii=False,indent=2),encoding='utf-8');browser.close();print(f'Actual Director scenario/editor/design/mobile checks passed for {len(results)} decks')

if __name__=='__main__':main()
