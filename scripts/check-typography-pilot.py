"""Reproducible Phase 4.2 fixture, isolated from user projects and model downloads."""
import argparse,base64,hashlib,importlib.util,json,sys,time
from pathlib import Path
from uuid import UUID,uuid5,NAMESPACE_URL
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'));sys.path.insert(0,str(ROOT/'backend/tests'))
from app.core import write_json
from app.db import Store,Project
from app.fonts import FontStore,normalize_font
from app.schemas import Brief,Presentation,CompositionSpec
from app.presentation import compose
from app.design_system import profile_from_deck
from app.visual_design import compose_base
from app.composition import choose
from app.composition_layouts import annotate
from typography_fixture import typography_fixture


def helpers():
    spec=importlib.util.spec_from_file_location('composition_pilot',ROOT/'scripts/check-composition-pilot.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def baseline(root):
    root.mkdir(parents=True,exist_ok=True);store=Store(root/'store');store.migrate()
    outline,scenes,specs=typography_fixture();pid=str(uuid5(NAMESPACE_URL,'localpresentation/typography-v2/fixture'))
    brief=Brief(name='QA adaptive typography',topic='Isolated typography baseline',style='midnight',slide_count=12)
    with store.session.begin() as s:
        p=s.get(Project,pid)
        if p is None:p=Project(id=pid,brief=brief.model_dump(mode='json'));s.add(p)
    fontpath=Path('C:/Windows/Fonts/georgia.ttf')
    if not fontpath.exists():fontpath=Path('/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf')
    assert fontpath.exists(),'An existing local Cyrillic font is required; no font is downloaded'
    font=normalize_font(fontpath.read_bytes(),'font/ttf')
    with store.session.begin() as s:asset=FontStore(store).create(s,pid,'Owned QA local font',font)
    base=compose(pid,brief,outline,'mock','authored QA');profile=profile_from_deck(base)
    deck=compose_base(base,outline,scenes,brief,'mock','authored QA',profile)
    for e in deck.slides[-1].elements:
        if e.kind=='text':e.font_family=None;e.font_asset_id=UUID(asset['id'])
    reports=[];start=time.perf_counter();h=helpers()
    with h.ResourceSample() as resources:
        for i,s in enumerate(deck.slides):
            try:deck.slides[i],r=choose(deck,annotate(s,scenes[i]),CompositionSpec(**specs[i]),profile,font_loader=FontStore(store).loader(pid))
            except ValueError as error:
                deck.slides[i]=annotate(s,scenes[i]);r={**getattr(error,'report',{}),'failure':str(error),'position':i+1}
            reports.append(r)
    prior=ROOT/'test-results/composition-v2/final/real/after/presentation.json'
    if prior.exists():
        previous=Presentation.model_validate_json(prior.read_text(encoding='utf-8'));deck.slides=[*previous.slides,*deck.slides]
    deck=Presentation.model_validate(deck.model_dump(mode='json'));deck.project_id=pid
    with store.session.begin() as s:s.get(Project,pid).presentation=deck.model_dump(mode='json')
    store.mirror(pid)
    image=ROOT/'test-results/design-tools-palette-image.jpg'
    image_loader=(lambda _: 'data:image/jpeg;base64,'+base64.b64encode(image.read_bytes()).decode()) if image.exists() else None
    # Export a frozen pre-change baseline, including the accepted seven-slide output.
    folder=root/'baseline';folder.mkdir(exist_ok=True)
    from app.renderers.engine import export_pdf,render_html,rendered_page,inspect_layout
    write_json(folder/'presentation.json',deck.model_dump(mode='json'));write_json(folder/'outline.json',outline.model_dump(mode='json'));write_json(folder/'scenes.json',scenes);write_json(folder/'specs.json',specs)
    (root/'baseline.pdf').write_bytes(export_pdf(deck,image_loader,FontStore(store).loader(pid)))
    with rendered_page(render_html(deck,image_loader,FontStore(store).loader(pid))) as page:
        for i in range(len(deck.slides)):page.locator('.slide').nth(i).screenshot(path=str(folder/f'slide-{i+1:02d}.png'))
    write_json(folder/'composition-report.json',reports)
    write_json(folder/'performance-report.json',dict(resources=resources.report,candidate_seconds=sum(r['seconds'] for r in reports),browser_passes=sum(r['browser_passes'] for r in reports),llm_calls=0))
    write_json(folder/'quality-report.json',dict(overflows=inspect_layout(deck,image_loader,FontStore(store).loader(pid)),mock=True,source_sha256=hashlib.sha256(outline.model_dump_json().encode()).hexdigest()))
    write_json(root/'fixture-state.json',dict(project_id=pid,font_id=asset['id'],custom_font_source=str(fontpath),font_sha256=hashlib.sha256(font[0]).hexdigest(),saved_phase41_slides=7 if prior.exists() else 0))
    store.engine.dispose();print(json.dumps(dict(baseline_slides=len(deck.slides),seconds=time.perf_counter()-start,source_text_preserved=True)))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['baseline','after','benchmark','real'],required=True);ap.add_argument('--output',type=Path,default=ROOT/'test-results/typography-v2')
    ap.add_argument('--url',default='http://127.0.0.1:8080');ap.add_argument('--cleanup',action='store_true');args=ap.parse_args()
    if args.mode=='baseline':baseline(args.output)
    elif args.mode=='after':after(args.output)
    elif args.mode=='benchmark':benchmark(args.output)
    else:real(args)


def after(root):
    from app.schemas import AdaptiveCompositionSpec
    from app.typography_layout import assign_roles
    from app.typography_policy import policy
    from app.typography_fonts import Registry
    from app.typography_engine import choose as typography_choose
    from app.renderers.engine import export_pdf,render_html,rendered_page,inspect_layout
    from collections import Counter
    from PIL import Image,ImageDraw,ImageFont
    state=json.loads((root/'fixture-state.json').read_text(encoding='utf-8'));store=Store(root/'store');store.migrate();pid=state['project_id']
    original=Presentation.model_validate_json((root/'baseline/presentation.json').read_text(encoding='utf-8'));deck=original.model_copy(deep=True);p=policy('educational')
    outline,scenes,specs=typography_fixture();offset=state['saved_phase41_slides'];plans=[]
    for i,slide in enumerate(deck.slides):
        raw=slide.composition.model_dump(mode='json') if slide.composition else {'layout_family':'text-only'}
        raw['version']='2.1'
        if i>=offset:raw.update(specs[i-offset])
        if i-offset==1:raw['visual_emphasis']='question'
        if i-offset==2:raw['visual_emphasis']='key_statement'
        if i-offset==3:raw['visual_emphasis']='warning'
        if i-offset==8:raw['visual_emphasis']='metric'
        if i-offset==9:raw['visual_emphasis']='call_to_action'
        spec=AdaptiveCompositionSpec.model_validate(raw);plans.append(spec);deck.slides[i]=assign_roles(slide,spec,p)
    registry=Registry(store,pid);font_report=registry.bind(deck,p)
    write_json(root/'bound-input.json',deck.model_dump(mode='json'));write_json(root/'adaptive-specs.json',[s.model_dump(mode='json') for s in plans])
    folder=root/'after';folder.mkdir(exist_ok=True);reports=[];failures=[];captures=[]
    image=ROOT/'test-results/design-tools-palette-image.jpg';loader=(lambda _: 'data:image/jpeg;base64,'+base64.b64encode(image.read_bytes()).decode()) if image.exists() else None
    h=helpers();profile=profile_from_deck(original)
    with h.ResourceSample() as resources:
        for i,s in enumerate(deck.slides):
            try:
                deck.slides[i],r=typography_choose(deck,s,plans[i],profile,loader,FontStore(store).loader(pid),p,capture=lambda c,r,m:captures.append((c,r,m)))
            except ValueError as error:
                r=getattr(error,'report',{});failures.append(dict(slide=i+1,error=str(error)));write_json(folder/f'failure-{i+1:02d}.json',r)
                print(json.dumps(dict(failed=i+1,error=str(error))),flush=True);continue
            reports.append(r);print(json.dumps(dict(slide=i+1,family=r['selected']['layout_family'],seconds=r['seconds'])),flush=True)
    write_json(folder/'presentation.json',deck.model_dump(mode='json'));write_json(root/'composition-report.json',reports)
    write_json(root/'typography-decisions.json',[r.get('typography_decisions',[]) for r in reports]);write_json(root/'font-report.json',font_report)
    write_json(root/'performance-report.json',dict(resources=resources.report,candidate_seconds=sum(r['seconds'] for r in reports),browser_sessions=sum(r['browser_sessions'] for r in reports),measurement_rounds=sum(r['measurement_rounds'] for r in reports),font_probes=sum(r['font_probes'] for r in reports),llm_calls=0))
    assert not failures,failures
    for a,b in zip(original.slides,deck.slides):assert Counter(e.text for e in a.elements if e.kind=='text')==Counter(e.text for e in b.elements if e.kind=='text')
    (root/'typography-v2.pdf').write_bytes(export_pdf(deck,loader,FontStore(store).loader(pid)))
    with rendered_page(render_html(deck,loader,FontStore(store).loader(pid))) as page:
        for i in range(len(deck.slides)):page.locator('.slide').nth(i).screenshot(path=str(folder/f'slide-{i+1:02d}.png'))
    sheet=Image.new('RGB',(1280,48+len(deck.slides)*386),'#d9dce4');draw=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
    draw.text((16,12),'Composition 2.0 - baseline',font=font,fill='#111111');draw.text((656,12),'Adaptive typography 2.0',font=font,fill='#111111')
    for i,s in enumerate(deck.slides):
        for col,name in enumerate(('baseline','after')):
            with Image.open(root/name/f'slide-{i+1:02d}.png') as im:sheet.paste(im.convert('RGB').resize((640,360)),(col*640,48+i*386))
            draw.text((col*640+12,48+i*386+364),f'{i+1:02d}. '+s.title[:64],font=font,fill='#111111')
    sheet.save(root/'comparison-contact-sheet.png')
    weight_results=[]
    for i,(candidates,rows,_) in enumerate(captures):
        valid=[r for r in rows if r['valid']]
        weight_results.append({name:max(valid,key=lambda r:r['typography']['weight_comparison'][name])['spec'] for name in ('balanced','hierarchy','compact')})
    write_json(root/'weights-comparison.json',weight_results)
    write_json(root/'quality-report.json',dict(slides=len(deck.slides),text_identical=True,overflows=inspect_layout(deck,loader,FontStore(store).loader(pid)),failures=failures,weights_compared=3))
    store.engine.dispose();print(json.dumps(dict(after_slides=len(deck.slides),text_identical=True)))


def benchmark(root):
    """Paired same-font/asset benchmark, retaining the untouched pre-change baseline."""
    from app.schemas import AdaptiveCompositionSpec
    from app.typography_contracts import TypographyPolicy
    from app.typography_engine import choose as typography_choose
    from app.renderers.engine import export_pdf,render_html,rendered_page
    from PIL import Image,ImageDraw,ImageFont
    from collections import Counter
    source=Presentation.model_validate_json((root/'bound-input.json').read_text(encoding='utf-8'));specs=json.loads((root/'adaptive-specs.json').read_text(encoding='utf-8'))
    p=TypographyPolicy.model_validate_json(source.generation['typography_policy']);profile=profile_from_deck(source);store=Store(root/'store');fonts=FontStore(store).loader(str(source.project_id));image=ROOT/'test-results/design-tools-palette-image.jpg'
    loader=(lambda _: 'data:image/jpeg;base64,'+base64.b64encode(image.read_bytes()).decode()) if image.exists() else None
    h=helpers();outputs={};metrics={}
    for mode in ('baseline','typography'):
        deck=source.model_copy(deep=True);reports=[];failures=[]
        if mode=='baseline':
            for s in deck.slides:
                for e in s.elements:e.text_style=None;e.container_style=None
        with h.ResourceSample() as resources:
            for i,s in enumerate(deck.slides):
                raw=specs[i].copy()
                if mode=='baseline':
                    raw.pop('emphasis_quote',None);raw['version']='2.0'
                    if raw['visual_emphasis'] not in ('title','content','media','balanced'):raw['visual_emphasis']='content'
                    sp=CompositionSpec.model_validate(raw);fun=choose
                else:sp=AdaptiveCompositionSpec.model_validate(raw);fun=typography_choose
                try:deck.slides[i],r=fun(deck,s,sp,profile,loader,fonts)
                except ValueError as error:r=getattr(error,'report',{});failures.append(dict(slide=i+1,error=str(error)))
                reports.append(r)
        outputs[mode]=deck;metrics[mode]=dict(resources=resources.report,candidate_seconds=sum(r['seconds'] for r in reports),browser_sessions=sum(r.get('browser_sessions',r.get('browser_passes',0)) for r in reports),measurement_rounds=sum(r.get('measurement_rounds',r.get('browser_passes',0)) for r in reports),failures=failures,llm_calls=0)
        folder=root/('matched-baseline' if mode=='baseline' else 'matched-after');folder.mkdir(exist_ok=True)
        write_json(folder/'presentation.json',deck.model_dump(mode='json'));write_json(folder/'composition-report.json',reports)
        pdf=export_pdf(deck,loader,fonts)
        if mode=='baseline':
            frozen=root/'baseline/baseline.pdf'
            if not frozen.exists():frozen.write_bytes((root/'baseline.pdf').read_bytes())
        (root/('baseline.pdf' if mode=='baseline' else 'typography-v2.pdf')).write_bytes(pdf)
        with rendered_page(render_html(deck,loader,fonts)) as page:
            for i in range(len(deck.slides)):page.locator('.slide').nth(i).screenshot(path=str(folder/f'slide-{i+1:02d}.png'))
        print(json.dumps(dict(mode=mode,**metrics[mode])),flush=True)
    for a,b in zip(outputs['baseline'].slides,outputs['typography'].slides):
        assert Counter(e.text for e in a.elements if e.kind=='text')==Counter(e.text for e in b.elements if e.kind=='text')
        assert {(e.id,e.asset_id,e.font_asset_id) for e in a.elements}=={(e.id,e.asset_id,e.font_asset_id) for e in b.elements}
    metrics['overhead_seconds']=round(metrics['typography']['candidate_seconds']-metrics['baseline']['candidate_seconds'],4)
    metrics['candidate_time_ratio']=round(metrics['typography']['candidate_seconds']/metrics['baseline']['candidate_seconds'],3)
    write_json(root/'performance-report.json',metrics)
    a,b=outputs['baseline'],outputs['typography'];sheet=Image.new('RGB',(1280,48+len(a.slides)*386),'#d9dce4');d=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
    d.text((16,12),'Composition 2.0 - same embedded faces',font=font,fill='#111111');d.text((656,12),'Adaptive typography 2.0',font=font,fill='#111111')
    for i,s in enumerate(a.slides):
        for col,folder in enumerate(('matched-baseline','matched-after')):
            with Image.open(root/folder/f'slide-{i+1:02d}.png') as im:sheet.paste(im.convert('RGB').resize((640,360)),(col*640,48+i*386))
            d.text((col*640+12,48+i*386+364),f'{i+1:02d}. '+s.title[:64],font=font,fill='#111111')
    sheet.save(root/'comparison-contact-sheet.png');store.engine.dispose()


def real(args):
    """Six actual Gemma scenes/specs/reviews through the app's single GPU manager."""
    import httpx
    root=args.output/'real';root.mkdir(parents=True,exist_ok=True);path=root/'state.json'
    state=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    def save():write_json(path,state)
    outline,_,_=typography_fixture();outline=type(outline)(slides=[outline.slides[i] for i in [0,1,7,8,10,9]])
    with httpx.Client(base_url=args.url+'/api',timeout=360,trust_env=False) as c:
        def api(method,url,**kw):
            r=c.request(method,url,**kw);r.raise_for_status();return r.json()
        def digest(data):return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        def models():
            r=httpx.get('http://127.0.0.1:1234/api/v1/models',timeout=10,trust_env=False);r.raise_for_status();return {m['key']:m.get('loaded_instances',[]) for m in r.json()['models']}
        assert api('GET','/health')['provider']=='lmstudio'
        if not state:
            state.update(user_projects={p['id']:digest(api('GET','/projects/'+p['id'])) for p in api('GET','/projects')},trash=digest(api('GET','/projects?trashed=true')),templates=digest(api('GET','/templates')),instances_before=models())
            p=api('POST','/projects',json=dict(name='QA adaptive typography Gemma',topic='Isolated actual typography acceptance',style='midnight',slide_count=6,context_tokens=16384));state['project_id']=p['id'];save()
        pid=state['project_id'];p=api('GET',f'/projects/{pid}');assert p['brief']['name']=='QA adaptive typography Gemma'
        if args.cleanup:
            assert not any(r['status'] in ('running','queued') for r in api('GET',f'/projects/{pid}/runs'))
            p=api('DELETE',f'/projects/{pid}?revision={p["revision"]}');api('DELETE',f'/projects/{pid}/permanent?revision={p["revision"]}');state['cleaned']=True;save();print('Owned typography pilot removed');return
        if not p.get('storyboard'):
            p=api('PUT',f'/projects/{pid}/storyboard',json={'revision':p['revision'],'outline':outline.model_dump(mode='json')})
            p=api('POST',f'/projects/{pid}/storyboard/approve',json={'revision':p['revision'],'outline':outline.model_dump(mode='json')})
        if not state.get('run_id'):
            run=api('POST',f'/projects/{pid}/design',json={'revision':p['revision'],'design':dict(style='midnight',semantic_design=True,composition_engine='v2',typography_engine='v2',typography_profile='educational',include_images=False,vision_review=True)})
            state['run_id']=run['id'];save()
        def current_run():return next(r for r in api('GET',f'/projects/{pid}/runs') if r['id']==state['run_id'])
        run=current_run()
        if run['status'] in ('failed','cancelled','interrupted'):api('POST',f'/runs/{run["id"]}/resume')
        with helpers().ResourceSample() as resources:
            deadline=time.monotonic()+2400;last=None
            while time.monotonic()<deadline:
                run=current_run();marker=(run['status'],run['stage'],run['progress'])
                if marker!=last:print(json.dumps(dict(status=marker[0],stage=marker[1],progress=marker[2])),flush=True);last=marker
                if run['status'] not in ('running','queued'):break
                time.sleep(2)
        state.setdefault('attempt_resources',[]).append(resources.report);save();write_json(root/'performance-report.json',state['attempt_resources'])
        report=api('GET',f'/runs/{run["id"]}/visual');write_json(root/'composition-report.json',report)
        metrics=api('GET',f'/runs/{run["id"]}/plan');write_json(root/'token-metrics.json',metrics)
        assert run['status']=='completed',run
        project=api('GET',f'/projects/{pid}');deck=project['presentation'];assert deck['generation']['typography_version']=='2.0' and project['storyboard']['outline']==outline.model_dump(mode='json')
        for s,o in zip(deck['slides'],outline.slides):
            text='\n'.join(e['text'] for e in s['elements'] if e['kind']=='text');assert o.title in text and all(b in text for b in o.bullets)
        write_json(root/'presentation.json',deck);write_json(root/'typography-decisions.json',[r['typography_decisions'] for r in report['composition_report']]);write_json(root/'quality-report.json',report['qa'])
        pdf=c.get(f'/projects/{pid}/export/pdf',timeout=120);pdf.raise_for_status();(root/'typography-v2.pdf').write_bytes(pdf.content)
        for key,d in state['user_projects'].items():assert digest(api('GET','/projects/'+key))==d,'User project changed'
        assert digest(api('GET','/templates'))==state['templates'] and digest(api('GET','/projects?trashed=true'))==state['trash']
        state.update(completed=True,instances_after=models(),user_data_unchanged=True)
        assert state['instances_before']==state['instances_after'];save()
        print(json.dumps(dict(completed=True,slides=6,text_preserved=True,calls=len(metrics['metrics']['calls']),resources=resources.report)),flush=True)


if __name__=='__main__':main()
