"""Frozen, isolated before/after composition fixture; never generates images."""
from __future__ import annotations
import argparse, base64, hashlib, json, sys, time, threading
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL
from PIL import Image, ImageDraw, ImageFont
import psutil

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from app.schemas import Brief, Outline, Presentation
from app.presentation import compose
from app.design_system import profile_from_deck, check_design
from app.visual_design import compose_base, compose_slide
from app.renderers.engine import export_pdf, render_html, rendered_page, inspect_layout, fit_scene_text
from app.db import Store, Project
from app.core import write_json


sys.path.insert(0,str(ROOT/'backend/tests'))
from composition_fixture import fixture


def artifacts(deck,scenes,folder,report,image_loader=None):
    folder.mkdir(parents=True,exist_ok=True)
    write_json(folder/'presentation.json',deck.model_dump(mode='json'));write_json(folder/'scenes.json',scenes)
    (folder/'presentation.pdf').write_bytes(export_pdf(deck,image_loader))
    thumbs=[]
    with rendered_page(render_html(deck,image_loader)) as page:
        for i in range(len(deck.slides)):
            path=folder/f'slide-{i+1:02d}.png';page.locator('.slide').nth(i).screenshot(path=str(path))
            with Image.open(path) as im:thumbs.append(im.convert('RGB').resize((512,288)))
    sheet=Image.new('RGB',(1024,((len(thumbs)+1)//2)*316),'#d9dce4');draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15) if Path('C:/Windows/Fonts/arial.ttf').exists() else ImageFont.load_default()
    for i,im in enumerate(thumbs):
        x,y=(i%2)*512,(i//2)*316;sheet.paste(im,(x,y));draw.text((x+12,y+294),f'{i+1:02d} - {deck.slides[i].title}',fill='#111111',font=font)
    sheet.save(folder/'contact.jpg',quality=93)
    write_json(folder/'qa.json',report)


class ResourceSample:
    """Observed host/process peaks, not GPU estimates. No command lines recorded."""
    def __init__(self):self.stop=threading.Event();self.samples=[]
    def __enter__(self):
        self.started=time.perf_counter();self.cpu=time.process_time()
        def sample():
            while not self.stop.is_set():
                lm=[]
                for p in psutil.process_iter(['pid','name']):
                    try:
                        name=(p.info['name'] or '').lower()
                        if 'lm studio' in name or 'llama' in name:lm.append(p.memory_info().rss)
                    except (psutil.Error,AttributeError):pass
                own=psutil.Process();rss=own.memory_info().rss
                for p in own.children(recursive=True):
                    try:rss+=p.memory_info().rss
                    except psutil.Error:pass
                self.samples.append(dict(tree_rss=rss,lm_rss=sum(lm),available=psutil.virtual_memory().available))
                self.stop.wait(.5)
        self.thread=threading.Thread(target=sample,daemon=True);self.thread.start();return self
    def __exit__(self,*args):
        self.stop.set();self.thread.join(3)
        self.report=dict(seconds=round(time.perf_counter()-self.started,3),python_cpu_seconds=round(time.process_time()-self.cpu,3),
            samples=len(self.samples),sample_interval_seconds=.5,
            python_and_children_peak_rss_bytes=max((r['tree_rss'] for r in self.samples),default=0),
            lm_studio_named_processes_peak_rss_bytes=max((r['lm_rss'] for r in self.samples),default=0),
            minimum_host_available_ram_bytes=min((r['available'] for r in self.samples),default=0),
            gpu_peak_bytes=None,gpu_note='GPU peak/utilization not measured; RSS includes shared pages and is not unique physical RAM')


def real_pilot(args):
    import httpx
    from collections import Counter
    from app.composition import VERSION
    root=args.output.resolve()/'real';root.mkdir(parents=True,exist_ok=True)
    statepath=root/'state.json';state=json.loads(statepath.read_text(encoding='utf-8')) if statepath.exists() else {}
    def save():write_json(statepath,state)
    prior=root/'resource-observation.json'
    if state and prior.exists() and not state.get('resource_attempts'):
        state['resource_attempts']=[json.loads(prior.read_text(encoding='utf-8'))];save()
    outline,_=fixture()
    with httpx.Client(base_url=args.url+'/api',timeout=360,trust_env=False) as c:
        def api(method,path,**kw):
            r=c.request(method,path,**kw);r.raise_for_status();return r.json()
        def digest(data):return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        def instances():
            r=httpx.get('http://127.0.0.1:1234/api/v1/models',timeout=10,trust_env=False);r.raise_for_status()
            return {m['key']:m.get('loaded_instances',[]) for m in r.json()['models']}
        health=api('GET','/health');assert health['provider']=='lmstudio' and not health['mock']
        if not state:
            projects=api('GET','/projects')
            state.update(user_project_hashes={p['id']:digest(api('GET','/projects/'+p['id'])) for p in projects},trash_hash=digest(api('GET','/projects?trashed=true')),templates_hash=digest(api('GET','/templates')),instances_before=instances())
            p=api('POST','/projects',json=dict(name='QA Composition v2 real Gemma',topic='Isolated composition acceptance',slide_count=len(outline.slides),style='midnight',context_tokens=16384))
            state['project_id']=p['id'];save()
            p=api('PUT',f'/projects/{p["id"]}/storyboard',json={'revision':p['revision'],'outline':outline.model_dump(mode='json')})
            api('POST',f'/projects/{p["id"]}/storyboard/approve',json={'revision':p['revision'],'outline':outline.model_dump(mode='json')})
        pid=state['project_id']
        def current():return api('GET',f'/projects/{pid}')
        p=current();assert p['brief']['name']=='QA Composition v2 real Gemma'
        if not p.get('storyboard'):
            p=api('PUT',f'/projects/{pid}/storyboard',json={'revision':p['revision'],'outline':outline.model_dump(mode='json')})
            p=api('POST',f'/projects/{pid}/storyboard/approve',json={'revision':p['revision'],'outline':outline.model_dump(mode='json')})
        if args.cleanup:
            assert not any(r['status'] in ('queued','running') for r in api('GET',f'/projects/{pid}/runs'))
            p=api('DELETE',f'/projects/{pid}?revision={p["revision"]}');api('DELETE',f'/projects/{pid}/permanent?revision={p["revision"]}')
            state['cleaned']=True;save();print('Owned real pilot removed');return
        if not state.get('run_id'):
            run=api('POST',f'/projects/{pid}/design',json={'revision':p['revision'],'design':dict(style='midnight',semantic_design=True,composition_engine='v2',include_images=True,vision_review=True,
                slide_image_policies={str(i+1):'required' if i in (1,2,3,5) else 'off' for i in range(len(outline.slides))})})
            state['run_id']=run['id'];save()
        def run():return next(r for r in api('GET',f'/projects/{pid}/runs') if r['id']==state['run_id'])
        if run()['status'] in ('failed','cancelled','interrupted'):api('POST',f'/runs/{state["run_id"]}/resume')
        with ResourceSample() as resources:
            deadline=time.monotonic()+2400;last=None
            while time.monotonic()<deadline:
                r=run();marker=(r['status'],r['stage'],r['progress'])
                if marker!=last:print(json.dumps(dict(status=marker[0],stage=marker[1],progress=marker[2])),flush=True);last=marker
                if r['status'] not in ('queued','running'):break
                time.sleep(2)
        write_json(root/'resource-observation.json',resources.report)
        state.setdefault('resource_attempts',[]).append(resources.report);save()
        report=api('GET',f'/runs/{state["run_id"]}/visual');write_json(root/'visual-report.json',report)
        write_json(root/'token-metrics.json',api('GET',f'/runs/{state["run_id"]}/plan'))
        assert r['status']=='completed',r
        p=current();assert p['storyboard']['outline']==outline.model_dump(mode='json')
        deck=Presentation.model_validate(p['presentation']);assert deck.generation['composition_version']==VERSION
        profile=profile_from_deck(deck);scenes=report['scenes'];brief=Brief.model_validate(p['brief'])
        base=compose(pid,brief.model_copy(update={'include_images':False}),outline,'lmstudio',r['model'])
        baseline=compose_base(base,outline,scenes,brief,'lmstudio',r['model'],profile)
        failures=[]
        with ResourceSample() as before_resources:
            for i,slide in enumerate(baseline.slides):
                try:baseline.slides[i]=compose_slide(baseline,slide,profile)
                except ValueError as error:failures.append(dict(slide=i+1,error=str(error)))
            baseline,adjustments,overflows=fit_scene_text(baseline)
        # Both exports use the identical already-existing local raster, if supplied.
        loader=None
        if args.image:
            raw=args.image.read_bytes();uri='data:image/jpeg;base64,'+base64.b64encode(raw).decode()
            asset_id=uuid5(NAMESPACE_URL,'localpresentation/composition-v2/qa-raster')
            for d in (baseline,deck):
                image=next(e for s in d.slides for e in s.elements if e.kind=='image');image.asset_id=asset_id
            loader=lambda _:uri
        for original,after in zip(baseline.slides,deck.slides):
            assert Counter(e.text for e in original.elements if e.kind=='text')==Counter(e.text for e in after.elements if e.kind=='text')
        common=dict(mock=False,source_sha256=digest(outline.model_dump(mode='json')),model=r['model'],provider=r['provider'])
        artifacts(baseline,scenes,root/'baseline',{**common,'failures':failures,'overflows':overflows,'adjustments':adjustments,'resources':before_resources.report,'design':check_design(baseline,profile)},loader)
        artifacts(deck,scenes,root/'after',{**common,'resources':resources.report,'qa':report['qa'],'selections':report['composition_report'],'design':check_design(deck,profile)},loader)
        state.update(completed=True,instances_after=instances(),source_sha256=common['source_sha256'],text_identical=True)
        assert state['instances_before']==state['instances_after'],'User model instances changed'
        assert digest(api('GET','/templates'))==state['templates_hash'],'Templates changed'
        assert digest(api('GET','/projects?trashed=true'))==state['trash_hash'],'Trash changed'
        for key,value in state['user_project_hashes'].items():assert digest(api('GET','/projects/'+key))==value,'User project changed'
        state['user_data_unchanged']=True;save();print(json.dumps(dict(completed=True,slides=len(deck.slides),text_identical=True,user_data_unchanged=True,resources=resources.report)),flush=True)


def atlas(args):
    from typing import get_args
    from app.schemas import LayoutFamily,CompositionSpec
    from app.composition_layouts import annotate,arrange
    from app.composition_qa import assess
    from app.renderers.engine import measure_candidates
    outline,scenes=fixture();brief=Brief(name='QA composition family atlas',topic='Authored native layout atlas',style='midnight',include_images=True)
    deck=compose(str(uuid5(NAMESPACE_URL,'localpresentation/composition-v2/atlas')),brief.model_copy(update={'include_images':False}),outline,'mock','authored QA fixture');profile=profile_from_deck(deck)
    deck=compose_base(deck,outline,scenes,brief,'mock','authored QA fixture',profile);result=[];reports=[];used=[]
    for family in get_args(LayoutFamily):
        index=2 if family=='bento' else 1 if family=='comparison' else 3 if family=='process' else 0
        source=annotate(deck.slides[index],scenes[index]);source.id=uuid5(NAMESPACE_URL,'atlas/'+family)
        mapping={e.id:uuid5(source.id,str(e.id)) for e in source.elements}
        for e in source.elements:
            old=e.id;e.id=mapping[old]
            if e.connector_from:e.connector_from=mapping[e.connector_from];e.connector_to=mapping[e.connector_to]
        if family.startswith(('media-','full-bleed-')) or family=='asymmetric-split':
            if not any(e.kind=='image' for e in source.elements):
                from app.schemas import Element
                source.elements.append(Element(kind='image',x=800,y=240,width=416,height=368,image_prompt='QA existing image'))
        media=any(e.kind=='image' for e in source.elements)
        placement='left' if family.endswith('-left') else 'bottom' if family=='media-bottom' else 'right' if media else 'none'
        spec=CompositionSpec(layout_family=family,media_placement=placement,content_density='compact' if family=='bento' else 'regular')
        result.append(arrange(source,spec,profile));used.append((source,spec))
    deck.slides=result;deck.generation['composition_version']='2.0';deck=Presentation.model_validate(deck.model_dump(mode='json'));result=deck.slides
    loader=None
    if args.image:
        uri='data:image/jpeg;base64,'+base64.b64encode(args.image.read_bytes()).decode();asset_id=uuid5(NAMESPACE_URL,'atlas/raster')
        for s in deck.slides:
            for e in s.elements:
                if e.kind=='image':e.asset_id=asset_id
        loader=lambda _:uri
        # Account for the explicit shared test raster in both sides of the QA invariant.
        for source,_ in used:
            for e in source.elements:
                if e.kind=='image':e.asset_id=asset_id
    for start in range(0,len(result),6):
        batch=result[start:start+6];rows=measure_candidates(deck,batch,loader)
        for i,(candidate,measured) in enumerate(zip(batch,rows),start):
            source,spec=used[i];report=assess(deck,source,candidate,profile,measured,spec)
            assert report['valid'],(spec.layout_family,report['critical']);reports.append({'family':spec.layout_family,**report})
    artifacts(deck,[scenes[2 if s.composition.layout_family=='bento' else 1 if s.composition.layout_family=='comparison' else 3 if s.composition.layout_family=='process' else 0] for s in deck.slides],args.output/'atlas',{'mock':True,'families':reports},loader)
    print(json.dumps({'families':len(result),'valid':all(r['valid'] for r in reports)}))


def real_tools(args):
    import httpx
    from collections import Counter
    root=args.output/'real';state=json.loads((root/'state.json').read_text(encoding='utf-8'));pid=state['project_id']
    with httpx.Client(base_url=args.url+'/api',timeout=360,trust_env=False) as c:
        health=c.get('/health').json();assert health['provider']=='lmstudio' and not health['mock']
        response=c.get(f'/projects/{pid}');response.raise_for_status();project=response.json();deck=project['presentation']
        assert project['brief']['name']=='QA Composition v2 real Gemma' and deck['generation']['composition_version']=='2.0'
        slide=next(s for s in deck['slides'] if not any(e['kind']=='image' for e in s['elements']) and any(e.get('shape_purpose')=='semantic_container' for e in s['elements']))
        with ResourceSample() as resources:
            response=c.post(f'/projects/{pid}/regenerate',json={'revision':project['revision'],'presentation':deck,'slide_id':slide['id'],'method':'tools',
                'instruction':'Добавь один новый блок с фото рабочего места и перекомпонуй слайд. Сохрани весь текущий текст и существующие смысловые контейнеры, цвета и шрифты. Изображение пока оставь местом с промптом. Примени инструменты, проверь превью и подготовь предложение.'})
            response.raise_for_status()
        result=response.json();candidate=result['slide'];assert result['provider']=='lmstudio' and not result['mock']
        assert Counter(e['text'] for e in slide['elements'] if e['kind']=='text')==Counter(e['text'] for e in candidate['elements'] if e['kind']=='text')
        old={(e['id'],e.get('group_id'),e.get('shape_purpose')) for e in slide['elements']};new={(e['id'],e.get('group_id'),e.get('shape_purpose')) for e in candidate['elements']}
        assert old<=new and sum(e['kind']=='image' for e in candidate['elements'])==1
        assert result['tool_trace'][-1]['tool']=='finish_proposal' and not any(t['error'] for t in result['tool_trace'])
        assert c.get(f'/projects/{pid}').json()==project,'Draft changed saved content'
        write_json(root/'tool-proposal.json',result);write_json(root/'tool-resources.json',resources.report)
        print(json.dumps(dict(tool_calls=[t['tool'] for t in result['tool_trace']],saved_project_unchanged=True,groups_preserved=True,resources=resources.report)))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['baseline','after','real','atlas','tools'],required=True);ap.add_argument('--output',type=Path,default=ROOT/'test-results/composition-v2')
    ap.add_argument('--url',default='http://127.0.0.1:8080');ap.add_argument('--cleanup',action='store_true');ap.add_argument('--image',type=Path,help='Existing owned QA JPEG; reused, never generated');args=ap.parse_args()
    if args.mode=='real':return real_pilot(args)
    if args.mode=='atlas':return atlas(args)
    if args.mode=='tools':return real_tools(args)
    root=args.output.resolve();root.mkdir(parents=True,exist_ok=True)
    outline,scenes=fixture();brief=Brief(name='QA Composition v2',topic='Практическое знакомство с ИИ',slide_count=len(outline.slides),include_images=True,style='midnight')
    pid=str(uuid5(NAMESPACE_URL,'localpresentation/composition-v2/fixture'))
    start=time.perf_counter();cpu=time.process_time()
    base=compose(pid,brief.model_copy(update={'include_images':False}),outline,'mock','authored QA fixture');profile=profile_from_deck(base,brief)
    deck=compose_base(base,outline,scenes,brief,'mock','authored QA fixture',profile)
    failures=[];selections=[]
    if args.mode=='baseline':
        for i,slide in enumerate(deck.slides):
            try:deck.slides[i]=compose_slide(deck,slide,profile)
            except ValueError as error:failures.append(dict(slide=i+1,error=str(error)))
        deck,adjustments,overflow=fit_scene_text(deck)
    else:
        from app.composition import choose,default_spec
        from app.composition_layouts import annotate
        for i,slide in enumerate(deck.slides):
            slide=annotate(slide,scenes[i]);spec=default_spec(slide,scenes[i],i,len(deck.slides))
            deck.slides[i],report=choose(deck,slide,spec,profile);selections.append(report)
        deck.generation['composition_version']='2.0';adjustments=[];overflow=inspect_layout(deck)
    fingerprint=hashlib.sha256(outline.model_dump_json().encode()).hexdigest()
    report=dict(mode=args.mode,source_sha256=fingerprint,mock=True,seconds=time.perf_counter()-start,cpu_seconds=time.process_time()-cpu,
        overflows=overflow,failures=failures,adjustments=adjustments,design=check_design(deck,profile),selections=selections)
    store=Store(root/'store');store.migrate()
    with store.session.begin() as s:
        p=s.get(Project,pid)
        if p is None:p=Project(id=pid,brief=brief.model_dump(mode='json'));s.add(p)
        p.presentation=deck.model_dump(mode='json');p.storyboard=dict(version='1.0',status='approved',outline=outline.model_dump(mode='json'),provider='mock',model='authored QA fixture',rewritten={})
    store.mirror(pid);store.engine.dispose()
    write_json(root/'outline.json',outline.model_dump(mode='json'));artifacts(deck,scenes,root/args.mode,report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('design','selections','adjustments')},ensure_ascii=False))


if __name__=='__main__':main()
