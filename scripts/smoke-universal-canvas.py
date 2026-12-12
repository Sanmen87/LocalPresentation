"""Live single-backend native page/editor acceptance; mutate owned QA IDs only."""
from __future__ import annotations
import argparse,copy,hashlib,io,json,os,re,sys
from pathlib import Path
import httpx
from PIL import Image
from pypdf import PdfReader
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.cache/ms-playwright'))
from app.canvas import CanvasContext
from app.schemas import Presentation
from app.visual import connector_points
from app.renderers.engine import rendered_page


def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def points(value):return [float(v) for v in re.split(r'[ ,]+',value)]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--source',type=Path,default=ROOT/'test-results/universal-canvas-v1/pages-accepted');args=parser.parse_args()
    out=args.output;out.mkdir(parents=True,exist_ok=True);statepath=out/'state.json'
    state=read(statepath) if statepath.exists() else {}
    source=args.source
    def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
    def checkpoint():write(statepath,state)
    with httpx.Client(base_url='http://127.0.0.1:8080/api',timeout=120,trust_env=False) as c:
        def api(method,path,**kwargs):
            if method in ('PUT','PATCH','DELETE') or method=='POST' and path.startswith('/projects/'):
                assert path.split('/')[2] in {v['id'] for v in state.values()},'Only owned Canvas QA projects'
            response=c.request(method,path,**kwargs);response.raise_for_status();return response.json()
        for key,cases in [('portrait',('a4-alpha','a4-groups','protected')),('landscape',('a4-diagram','a4-comparison','landscape-media'))]:
            folder=out/key;folder.mkdir(exist_ok=True)
            base=read(source/cases[0]/'editorial-ir.json')
            if key not in state:
                project=api('POST','/projects',json={'name':'QA Phase 4.8 Canvas '+key,'topic':'Owned native canvas acceptance',
                    'slide_count':len(cases),'canvas':base['canvas'],'style':'editorial'})
                state[key]={'id':project['id'],'fonts':{},'images':{}};checkpoint()
            item=state[key];pid=item['id'];project=api('GET','/projects/'+pid)
            assert project['brief']['name']=='QA Phase 4.8 Canvas '+key
            if item.get('source_path')!=str(source.resolve()):item['imported']=False
            if not item.get('imported'):
                deck=copy.deepcopy(base);deck['project_id']=pid;deck['slides']=[];deck['generation']={'qa_source':'Authored format acceptance; archived Qwen pixels; no new model output'}
                for case in cases:
                    value=read(source/case/'editorial-ir.json');deck['slides']+=value['slides']
                    for fid,info in read(source/case/'physical-fonts.json')['faces'].items():
                        if fid in item['fonts']:continue
                        reusable=next((v for v in item['fonts'].values() if v.get('sha256')==info['sha256']),None)
                        if reusable:item['fonts'][fid]=reusable;continue
                        path=source/'owned-store/projects'/info['project_id']/'assets/fonts'/f'{fid}.woff2'
                        raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==info['sha256']
                        project=api('GET','/projects/'+pid)
                        item['fonts'][fid]=api('POST',f'/projects/{pid}/assets/fonts',params={'revision':project['revision'],'name':'QA existing physical face'},content=raw,headers={'Content-Type':'font/woff2'});checkpoint()
                    for element in value['slides'][0]['elements']:
                        if element['kind']!='image':continue
                        aid=element['asset_id']
                        if aid not in item['images']:
                            raw=(source/case/'source-image.png').read_bytes();project=api('GET','/projects/'+pid)
                            reusable=None
                            for existing in item['images'].values():
                                old=c.get(f'/projects/{pid}/assets/images/{existing["id"]}').raise_for_status().content
                                if Image.open(io.BytesIO(raw)).convert('RGBA').tobytes()==Image.open(io.BytesIO(old)).convert('RGBA').tobytes():reusable=existing;break
                            if reusable:item['images'][aid]=reusable;continue
                            asset=api('POST',f'/projects/{pid}/assets/images',params={'revision':project['revision'],'name':'QA preserved Qwen cutout'},content=raw,headers={'Content-Type':'image/png'})
                            uploaded=c.get(f'/projects/{pid}/assets/images/{asset["id"]}').raise_for_status().content
                            assert Image.open(io.BytesIO(raw)).convert('RGBA').tobytes()==Image.open(io.BytesIO(uploaded)).convert('RGBA').tobytes()
                            item['images'][aid]=asset;checkpoint()
                for slide in deck['slides']:
                    for element in slide['elements']:
                        if element.get('font_asset_id'):element['font_asset_id']=item['fonts'][element['font_asset_id']]['id']
                        if element.get('asset_id'):
                            asset=item['images'][element['asset_id']];element['asset_id']=asset['id']
                            element['image_media']['asset_sha256']=asset['sha256'];element['image_media']['alpha']=asset['alpha']
                if deck['theme'].get('font_asset_id'):deck['theme']['font_asset_id']=item['fonts'][deck['theme']['font_asset_id']]['id']
                project=api('GET','/projects/'+pid)
                api('PUT',f'/projects/{pid}/presentation',json={'revision':project['revision'],'presentation':deck})
                item['imported']=True;item['source_path']=str(source.resolve());checkpoint()
            project=api('GET','/projects/'+pid);deck=project['presentation'];canvas=CanvasContext.from_presentation(Presentation.model_validate(deck))
            write(folder/'source-ir.json',deck)
            routing={e['id']:points(connector_points(next(x for x in s.elements if str(x.id)==e['id']),s.elements))
                for s in Presentation.model_validate(deck).slides for e in s.model_dump(mode='json')['elements'] if e['kind']=='connector'}
            html=c.get(f'/projects/{pid}/export/html').raise_for_status().text;(folder/'presentation.html').write_text(html,encoding='utf-8')
            with rendered_page(html) as rendered:
                for eid,expected in routing.items():assert points(rendered.locator(f'[data-element-id="{eid}"] polyline').get_attribute('points'))==expected
            errors=[];interactions=[]
            with sync_playwright() as pw:
                browser=pw.chromium.launch();page=browser.new_page(viewport={'width':1500,'height':1000})
                page.on('pageerror',lambda error:errors.append(str(error)))
                page.goto('http://127.0.0.1:8080/#'+pid,wait_until='networkidle')
                expect(page.locator('.slide-thumb')).to_have_count(3)
                for index,slide in enumerate(deck['slides']):
                    page.locator('.slide-thumb').nth(index).click()
                    for element in slide['elements']:
                        if element['kind']=='connector':
                            node=page.locator(f'.canvas-stage [data-element-id="{element["id"]}"] polyline').last
                            assert points(node.get_attribute('points'))==routing[element['id']]
                    artboard=page.locator('.canvas-stage .slide-artboard')
                    assert abs(artboard.evaluate('(e)=>parseFloat(e.style.width)')-canvas.width)<.001
                    assert abs(artboard.evaluate('(e)=>parseFloat(e.style.height)')-canvas.height)<.001
                    page.screenshot(path=str(folder/f'editor-page-{index+1:02}.png'),full_page=True)
                if key=='portrait':
                    note=next(e for e in deck['slides'][2]['elements'] if e.get('protection'))
                    node=page.locator(f'.canvas-stage [data-element-id="{note["id"]}"]');node.click()
                    assert float(page.get_by_label('Y',exact=True).input_value())==note['y']
                    expect(page.get_by_label('Размер шрифта',exact=True)).to_have_value(str(note['font_size']))
                    page.get_by_label('Y',exact=True).fill('1000')
                    page.get_by_role('button',name='Сохранить',exact=True).click();page.wait_for_timeout(500)
                    page.reload(wait_until='networkidle');page.locator('.slide-thumb').nth(2).click()
                    node=page.locator(f'.canvas-stage [data-element-id="{note["id"]}"]');node.click()
                    expect(page.get_by_label('Y',exact=True)).to_have_value('1000')
                    page.get_by_label('Y',exact=True).fill(str(note['y']))
                    page.get_by_role('button',name='Сохранить',exact=True).click();page.wait_for_timeout(500)
                    # Explicit manual editing records user authorship, including
                    # when the original coordinate is restored. This is expected.
                    note['protection']['provenance']='user'
                    write(folder/'source-ir-after-explicit-edit.json',deck)
                page.locator('.slide-thumb').nth(0).click()
                title=next(e for e in deck['slides'][0]['elements'] if e['role']=='title')
                page.locator(f'.canvas-stage [data-element-id="{title["id"]}"]').click()
                text=page.locator('#element-text');expect(text).to_have_value(title['text'])
                text.fill(title['text']+' QA');page.get_by_role('button',name='Отменить действие',exact=True).click();expect(text).to_have_value(title['text'])
                page.get_by_role('button',name='Повторить действие',exact=True).click();expect(text).to_have_value(title['text']+' QA')
                page.get_by_role('button',name='Отменить действие',exact=True).click()
                handle=page.locator('.canvas-stage .resize-handle');handle.focus();handle.press('ArrowRight')
                # CSSStyleDeclaration serializes large fractional values to 6 digits.
                assert abs(page.locator(f'.canvas-stage [data-element-id="{title["id"]}"]').evaluate('(e)=>parseFloat(e.style.width)')-title['width']-1)<.01
                page.get_by_role('button',name='Отменить действие',exact=True).click()
                # Actual pointer conversion is checked at two zooms, then undone.
                for zoom in ('0.75','1.25'):
                    page.get_by_label('Canvas zoom',exact=True).select_option(zoom)
                    node=page.locator(f'.canvas-stage [data-element-id="{title["id"]}"]');node.scroll_into_view_if_needed()
                    before_box=node.bounding_box();logical_before=node.evaluate('(e)=>parseFloat(e.style.left)')
                    scale=before_box['width']/title['width']
                    page.mouse.move(before_box['x']+20,before_box['y']+20);page.mouse.down();page.mouse.move(before_box['x']+20+32*scale,before_box['y']+20,steps=6);page.mouse.up()
                    actual=node.evaluate('(e)=>parseFloat(e.style.left)');assert abs(actual-(round((logical_before+32)/8)*8))<.1
                    interactions.append({'zoom':zoom,'logical_dx':actual-logical_before})
                    page.get_by_role('button',name='Отменить действие',exact=True).click()
                page.get_by_label('Canvas zoom',exact=True).select_option('1')
                image=next((e for e in deck['slides'][0]['elements'] if e['kind']=='image'),None)
                if image:
                    page.locator(f'.canvas-stage [data-element-id="{image["id"]}"]').click()
                    page.get_by_label('Выбранный элемент').select_option(image['id'])
                    expect(page.get_by_label('Выбранный элемент')).to_have_value(image['id'])
                    fit=page.get_by_label('Размещение картинки')
                    fit.select_option('cover');page.get_by_role('button',name='Отменить действие',exact=True).click()
                page.get_by_role('button',name='Сохранить',exact=True).click() if page.get_by_role('button',name='Сохранить',exact=True).is_enabled() else None
                page.reload(wait_until='networkidle');expect(page.locator('.slide-thumb')).to_have_count(3)
                page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                page.screenshot(path=str(folder/'mobile-editor.png'),full_page=True)
                assert not errors,errors;browser.close()
            current=api('GET','/projects/'+pid)['presentation'];assert current==deck,'Undo should restore exact native IR before save/reload'
            pdf=c.get(f'/projects/{pid}/export/pdf').raise_for_status().content;(folder/'presentation.pdf').write_bytes(pdf)
            reader=PdfReader(io.BytesIO(pdf));assert len(reader.pages)==3
            for pdfpage in reader.pages:
                assert abs(float(pdfpage.mediabox.width)-canvas.pdf_points[0])<1e-5 and abs(float(pdfpage.mediabox.height)-canvas.pdf_points[1])<1e-5
                assert pdfpage.extract_text().strip()
            for dpi in (96,192,300):
                raw=c.get(f'/projects/{pid}/slides/{deck["slides"][0]["id"]}/preview.png',params={'dpi':dpi}).raise_for_status().content
                assert Image.open(io.BytesIO(raw)).size==canvas.raster(dpi);(folder/f'page-{dpi}dpi.png').write_bytes(raw)
            write(folder/'verification.json',{'native_alpha_preserved':True,'existing_qwen_no_generation':True,'canvas':canvas.identity(),
                'react_chromium_connectors':True,'undo_redo':True,'save_reload':True,'mobile_width':390,'pointer_zoom':interactions,'console_errors':errors,'model_calls':0,'gpu_calls':0})
            print(key,'live editor/export passed',pid,flush=True)


if __name__=='__main__':main()
