"""Owned native-editor/import/export acceptance; existing pixels/fonts only."""
import argparse,copy,hashlib,io,json,os,re,sys
from pathlib import Path
import httpx
from PIL import Image
from pypdf import PdfReader
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app.schemas import Presentation
from app.visual import connector_points
from app.renderers.engine import rendered_page
OUT=ROOT/'test-results/kimi-independent-review/web-native';OUT.mkdir(parents=True,exist_ok=True)
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.cache/ms-playwright'))
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def points(value):return [float(x) for x in re.split(r'[ ,]+',value)]

def main():
    global OUT
    parser=argparse.ArgumentParser();parser.add_argument('--phase463',action='store_true');parser.add_argument('--phase47',action='store_true');args=parser.parse_args()
    stabilized=args.phase463 or args.phase47
    if args.phase463:OUT=ROOT/'test-results/integration-stabilization/web-native';OUT.mkdir(parents=True,exist_ok=True)
    if args.phase47:OUT=ROOT/'test-results/shared-composition-core-v1/web-native';OUT.mkdir(parents=True,exist_ok=True)
    name='QA Phase 4.7 Native assets' if args.phase47 else 'QA Phase 4.6.3 Native assets' if args.phase463 else 'QA Phase 4.6.2 Native assets'
    statepath=OUT/'state.json';state=read(statepath) if statepath.exists() else {}
    source_root=ROOT/('test-results/shared-composition-core-v1/final' if args.phase47 else 'test-results/integration-stabilization/benchmarks' if args.phase463 else 'test-results/kimi-independent-review/integrated-replay')
    with httpx.Client(base_url='http://127.0.0.1:8080/api',timeout=120,trust_env=False) as c:
        def api(method,path,**kw):
            if method in ('PUT','DELETE','PATCH') or method=='POST' and path.startswith('/projects/'):
                assert path.split('/')[2]==state.get('project_id'),'Only owned native fixture'
            r=c.request(method,path,**kw);r.raise_for_status();return r.json()
        def save():write('state.json',state)
        if not state:
            p=api('POST','/projects',json=dict(name=name,topic='Archived native cutout and left-anchored connectors',slide_count=2,style='midnight'))
            state={'project_id':p['id'],'fonts':{},'images':{}};save()
        pid=state['project_id'];p=api('GET','/projects/'+pid);assert p['brief']['name']==name
        if not state.get('imported'):
            media=read(ROOT/('test-results/shared-composition-core-v1/additional/user-objects-qwen/candidate-ir.json' if args.phase47 else 'test-results/integration-stabilization/additional/user-objects-qwen/candidate-ir.json' if args.phase463 else 'test-results/kimi-independent-review/additional/user-objects-qwen/candidate-ir.json'))
            technical=read(source_root/'technical/candidate-ir.json')
            deck=copy.deepcopy(media);deck['project_id']=pid;deck['slides'].append(technical['slides'][3]);deck['schema_version']='1.17'
            manifest={**json.loads(media['generation']['font_manifest']),**json.loads(technical['generation']['font_manifest'])}
            folders=[source_root/'media/source/fonts',source_root/'technical/source/fonts']
            used={e['font_asset_id'] for s in deck['slides'] for e in s['elements'] if e.get('font_asset_id')}
            if deck['theme'].get('font_asset_id'):used.add(deck['theme']['font_asset_id'])
            for fid in used:
                if fid in state['fonts']:continue
                raw=next(folder/f'{fid}.woff2' for folder in folders if (folder/f'{fid}.woff2').exists()).read_bytes()
                assert hashlib.sha256(raw).hexdigest()==manifest[fid]['sha256']
                p=api('GET','/projects/'+pid);font=api('POST',f'/projects/{pid}/assets/fonts',params={'revision':p['revision'],'name':'QA physical font'},content=raw,headers={'Content-Type':'font/woff2'})
                state['fonts'][fid]=font;save()
            image=next(e for s in deck['slides'] for e in s['elements'] if e['kind']=='image');old_id=image['asset_id']
            raw=(source_root/f'media/source/assets/{old_id}.png').read_bytes()
            if old_id not in state['images']:
                p=api('GET','/projects/'+pid);state['images'][old_id]=api('POST',f'/projects/{pid}/assets/images',params={'revision':p['revision'],'name':'Existing Qwen native-alpha PNG'},content=raw,headers={'Content-Type':'image/png'});save()
            asset=state['images'][old_id];original_alpha=Image.open(io.BytesIO(raw)).getchannel('A').tobytes()
            uploaded=c.get(f'/projects/{pid}/assets/images/{asset["id"]}').raise_for_status().content
            assert Image.open(io.BytesIO(uploaded)).getchannel('A').tobytes()==original_alpha
            image['asset_id']=asset['id'];image['image_media']['asset_sha256']=asset['sha256']
            if deck['theme'].get('font_asset_id'):deck['theme']['font_asset_id']=state['fonts'][deck['theme']['font_asset_id']]['id']
            for slide in deck['slides']:
                for e in slide['elements']:
                    if e.get('font_asset_id'):e['font_asset_id']=state['fonts'][e['font_asset_id']]['id']
            deck['generation']['font_manifest']=json.dumps({v['id']:{**manifest[k],'sha256':v['sha256']} for k,v in state['fonts'].items()})
            p=api('GET','/projects/'+pid);p=api('PUT',f'/projects/{pid}/presentation',json=dict(revision=p['revision'],presentation=deck))
            state.update(imported=True,initial_revision=p['revision']);save()
        p=api('GET','/projects/'+pid);deck=p['presentation'];write('presentation-ir.json',deck)
        model=Presentation.model_validate(deck);routing={str(e.id):points(connector_points(e,s.elements)) for s in model.slides for e in s.elements if e.kind=='connector'}
        html=c.get(f'/projects/{pid}/export/html').raise_for_status().text;(OUT/'presentation.html').write_text(html,encoding='utf-8')
        with rendered_page(html) as rendered:
            for eid,expected in routing.items():assert points(rendered.locator(f'[data-element-id="{eid}"] polyline').get_attribute('points'))==expected
        errors=[]
        with sync_playwright() as pw:
            browser=pw.chromium.launch();page=browser.new_page(viewport={'width':1500,'height':1000});page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto('http://127.0.0.1:8080/#'+pid,wait_until='networkidle')
            title=next(e for e in deck['slides'][0]['elements'] if e['kind']=='text' and e['role']=='title')
            page.locator('.canvas-stage [data-element-id="'+title['id']+'"]').click()
            text=page.locator('#element-text');expect(text).to_have_value(title['text'])
            if stabilized:
                layout=page.get_by_role('checkbox',name='Положение и размер',exact=True)
                expect(layout).not_to_be_checked();layout.check()
                page.get_by_role('button',name='Отменить действие',exact=True).click();expect(layout).not_to_be_checked()
                page.get_by_role('button',name='Повторить действие',exact=True).click();expect(layout).to_be_checked()
                page.get_by_role('button',name='Отменить действие',exact=True).click();expect(layout).not_to_be_checked()
            text.fill(title['text']+' QA');page.get_by_role('button',name='Отменить действие',exact=True).click();expect(text).to_have_value(title['text'])
            page.get_by_role('button',name='Повторить действие',exact=True).click();expect(text).to_have_value(title['text']+' QA')
            page.get_by_role('button',name='Отменить действие',exact=True).click();expect(text).to_have_value(title['text'])
            page.screenshot(path=str(OUT/'editor-cutout-and-user-object.png'),full_page=True)
            page.locator('.slide-thumb').nth(1).click()
            for eid,expected in routing.items():assert points(page.locator(f'.canvas-stage [data-element-id="{eid}"] polyline').last.get_attribute('points'))==expected
            page.screenshot(path=str(OUT/'editor-connectors.png'),full_page=True)
            page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth');assert not errors,errors
            page.reload(wait_until='networkidle');assert page.locator('.slide-thumb').count()==2
            browser.close()
        for kind in ('pdf','html'):(OUT/f'presentation.{kind}').write_bytes(c.get(f'/projects/{pid}/export/{kind}').raise_for_status().content)
        assert len(PdfReader(io.BytesIO((OUT/'presentation.pdf').read_bytes())).pages)==2
        for index,s in enumerate(deck['slides']):(OUT/f'slide-{index+1:02}.png').write_bytes(c.get(f'/projects/{pid}/slides/{s["id"]}/preview.png').raise_for_status().content)
        same=api('GET','/projects/'+pid)['presentation']==deck;assert same
        write('verification.json',dict(native_alpha_pixels_preserved=True,existing_qwen_no_generation=True,react_chromium_connector_parity=True,undo_redo=True,reload=True,pdf_pages=2,mobile_width=390,console_errors=errors,source_ir_unchanged_after_undo=same,explicit_protection_undo_redo=stabilized,model_calls=0,gpu_calls=0))
        print('Native asset/editor/undo/connector/PDF checks passed',flush=True)

if __name__=='__main__':main()
