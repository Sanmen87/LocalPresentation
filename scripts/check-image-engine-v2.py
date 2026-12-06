"""Real isolated Gemma/Qwen acceptance, existing ImageJobs and owned QA storage.

Run only during scripts/qwen-image21/maintenance.py enter. Checkpoints and all
raw results stay under test-results/image-engine-v2; no user database is opened.
"""
import argparse,hashlib,io,json,sys,time,threading
import logging
from datetime import datetime
from pathlib import Path
from uuid import uuid4
import httpx,psutil
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app.core import Settings,write_json
from app.main import create_app
from app.schemas import Presentation,Slide,Element,Theme
from app.image_contracts import QWEN_ID
from fastapi.testclient import TestClient

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))

def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['deck','series','reference','export','handoff']);args=parser.parse_args()
    out=ROOT/'test-results/image-engine-v2';out.mkdir(parents=True,exist_ok=True)
    maintenance=read(ROOT/'.cache/qwen-image21-pilot/maintenance.json')
    assert maintenance['backend_stopped'] and not maintenance.get('restored'),'Exclusive backend maintenance required'
    assert httpx.get('http://127.0.0.1:8080/api/health',trust_env=False).status_code in (502,503,504)
    runtime=ROOT/'.cache/qwen-image21-pilot/runtime';server=read(runtime/'server.json');proc=psutil.Process(server['pid'])
    assert str(runtime).lower() in proc.exe().lower() and abs(proc.create_time()-datetime.fromisoformat(server['created']).timestamp())<2
    models=httpx.get('http://127.0.0.1:1234/api/v1/models',trust_env=False).raise_for_status().json()['models']
    assert not any(m.get('loaded_instances') for m in models),'User-owned loaded models left untouched'
    settings=Settings(data_dir=ROOT/'.cache/image-engine-v2-qa/data',provider='lmstudio',image_provider='comfyui',lmstudio_model='google/gemma-4-12b',
        lmstudio_context_length=16384,lmstudio_max_tokens=4096,inference_timeout=300,api_token='',experimental_images=True,
        comfyui_owner_token=(ROOT/'.cache/comfy-runtime/owner-token.txt').read_text().strip(),qwen_owner_token=(runtime/'owner-token.txt').read_text().strip())
    statepath=out/'state.json';state=read(statepath) if statepath.exists() else {}
    def save():write_json(statepath,state)
    app=create_app(settings)
    logging.getLogger('httpx').setLevel(logging.WARNING)
    with TestClient(app) as c:
        def api(method,path,**kw):
            response=c.request(method,'/api'+path,**kw);assert response.status_code<400,(response.status_code,response.text[:1500]);return response.json()
        stop=threading.Event();samples=[]
        def observe():
            with httpx.Client(timeout=5,trust_env=False) as host:
                while not stop.is_set():
                    try:
                        device=host.get('http://127.0.0.1:8189/system_stats').raise_for_status().json()
                        tree=[proc,*proc.children(recursive=True)];mem=[p.memory_info() for p in tree];physical=psutil.virtual_memory()
                        samples.append(dict(unix=time.time(),host_available_bytes=physical.available,host_used_bytes=physical.used,
                            cpu_percent=psutil.cpu_percent(),qwen_tree_rss_bytes=sum(m.rss for m in mem),qwen_tree_private_bytes=sum(getattr(m,'private',0) for m in mem),
                            devices=device.get('devices'),backend_rss_bytes=psutil.Process().memory_info().rss))
                    except Exception as error:samples.append(dict(unix=time.time(),error=str(error)[:200]))
                    stop.wait(2)
        observer=threading.Thread(target=observe,daemon=True);observer.start()
        try:
            if args.action=='deck':
                outline=read(ROOT/'examples/image-engine-v2-educational.json');write_json(out/'approved-storyboard.json',outline)
                if not state.get('deck',{}).get('prepared'):
                    p=api('GET','/projects/'+state['deck']['project_id']) if 'deck' in state else api('POST','/projects',json=dict(name='QA Image Engine v2 Educational',topic=outline['slides'][0]['title'],slide_count=12,style='midnight',context_tokens=16384))
                    state['deck']=dict(project_id=p['id']);save()
                    p=api('PUT',f'/projects/{p["id"]}/storyboard',json=dict(revision=p['revision'],outline=outline))
                    p=api('POST',f'/projects/{p["id"]}/storyboard/approve',json=dict(revision=p['revision'],outline=outline))
                    # An explicitly authored canonical image task tests that
                    # existing empty image frames/prompts survive global design.
                    slides=[Slide(title=v['title'],layout='custom',elements=[Element(kind='text',role='title',text=v['title'],x=64,y=52,width=1100,height=100)],notes='',source_ids=[]) for v in outline['slides']]
                    slides[2].elements.append(Element(kind='image',x=760,y=210,width=430,height=430,image_prompt=outline['slides'][2]['image_prompt']))
                    deck=Presentation(project_id=p['id'],title=outline['slides'][0]['title'],language='ru',theme=Theme(name='custom',background='#111827',foreground='#f8fafc',accent='#2dd4bf',surface='#1e293b',font='Arial'),slides=slides)
                    p=api('PUT',f'/projects/{p["id"]}/presentation',json=dict(revision=p['revision'],presentation=deck.model_dump(mode='json')))
                    state['deck']['prepared']=True;save()
                pid=state['deck']['project_id'];p=api('GET','/projects/'+pid)
                if 'run_id' not in state['deck']:
                    design=dict(style='midnight',semantic_design=True,composition_engine='v2',typography_engine='v2',typography_profile='educational',art_direction_engine='v1',art_direction_style='educational',deck_director='v1',include_images=True,image_policy='auto',
                        slide_image_policies={1:'required',2:'required',3:'required',4:'off',5:'off',6:'off',7:'off',8:'required',9:'off',10:'off',11:'required',12:'required'},vision_review=False,
                        director_locks={4:{'family':'comparison'},5:{'family':'process'},6:{'family':'comparison'},7:{'family':'hero-statement'},9:{'family':'bento'}},
                        asset_settings=dict(engine='v2',mode='automatic',quality_mode='quality',quality_provider=QWEN_ID,research_acknowledged=True,usage_mode='research'))
                    run=api('POST',f'/projects/{pid}/design',json=dict(revision=p['revision'],design=design));state['deck']['run_id']=run['id'];save()
                else:
                    run=next(r for r in api('GET',f'/projects/{pid}/runs') if r['id']==state['deck']['run_id'])
                    if run['status'] in ('failed','cancelled','interrupted'):api('POST',f'/runs/{run["id"]}/resume')
                rid=state['deck']['run_id'];last=None;deadline=time.monotonic()+7200
                while time.monotonic()<deadline:
                    run=next(r for r in api('GET',f'/projects/{pid}/runs') if r['id']==rid)
                    marker=(run['status'],run['stage'],run['progress'])
                    if marker!=last:print(json.dumps(dict(stage=marker[1],status=marker[0],progress=marker[2])),flush=True);last=marker
                    if run['status'] not in ('running','queued'):break
                    time.sleep(2)
                report=api('GET',f'/runs/{rid}/visual');write_json(out/'visual-report.json',report);write_json(out/'token-metrics.json',api('GET',f'/runs/{rid}/plan'));write_json(out/'run.json',run)
                assert run['status']=='completed',run
                state['deck']['completed']=True;save()
            elif args.action=='series':
                if 'series' not in state:
                    p=api('POST','/projects',json=dict(name='QA Qwen 24 Sequential Images',topic='Isolated object and semantic binding study',slide_count=1,style='midnight'))
                    element=Element(kind='image',x=700,y=160,width=480,height=480,image_prompt='A single metal safe with a round door.')
                    deck=Presentation(project_id=p['id'],title='Sequential research',language='en',theme=Theme(name='custom',background='#111827',foreground='#f8fafc',accent='#2dd4bf',surface='#1e293b',font='Arial'),slides=[Slide(title='Research',layout='custom',elements=[element],notes='',source_ids=[])])
                    api('PUT',f'/projects/{p["id"]}/presentation',json=dict(revision=p['revision'],presentation=deck.model_dump(mode='json')))
                    state['series']=dict(project_id=p['id'],jobs=[]);save()
                entry=state['series'];pid=entry['project_id'];p=api('GET','/projects/'+pid);slide=p['presentation']['slides'][0];element=slide['elements'][0]
                cases=read(ROOT/'scripts/qwen-image21/prompts.json')
                for index in range(6):
                    if index<len(entry['jobs']):tid=entry['jobs'][index];task=api('GET',f'/projects/{pid}/image-tasks');task=next(t for t in task if t['id']==tid)
                    else:
                        prompt=cases[index%len(cases)]['prompt']
                        params=dict(provider_id=QWEN_ID,prompt=prompt,width=768,height=768,seed=2026124500+4*index,variant_count=4,palette_mode='natural',research_acknowledged=True)
                        task=api('POST',f'/projects/{pid}/image-tasks',json=dict(revision=p['revision'],slide_id=slide['id'],element=element,parameters=params));tid=task['id'];entry['jobs'].append(tid);save()
                    if task['status'] in ('failed','interrupted','cancelled'):api('POST',f'/projects/{pid}/image-tasks/{tid}/resume')
                    deadline=time.monotonic()+2400;last=None
                    while time.monotonic()<deadline:
                        task=next(t for t in api('GET',f'/projects/{pid}/image-tasks') if t['id']==tid)
                        marker=(task['status'],task.get('completed_variants'),task['stage'])
                        if marker!=last:print(json.dumps(dict(series=index+1,status=marker[0],completed_variants=marker[1],stage=marker[2])),flush=True);last=marker
                        if task['status'] not in ('queued','running'):break
                        time.sleep(2)
                    write_json(out/f'series-job-{index+1:02}.json',task);assert task['status']=='completed',task
                entry['completed']=True;save()
            elif args.action=='reference':
                pid=state['deck']['project_id'];p=api('GET','/projects/'+pid)
                slide=next(s for s in p['presentation']['slides'] if any(e.get('image_media',{}).get('kind')=='isolated_object' for e in s['elements'] if e.get('image_media')))
                element=next(e for e in slide['elements'] if e.get('image_media') and e['image_media']['kind']=='isolated_object')
                source=api('GET',f'/projects/{pid}/assets/images');asset=next(a for a in source if a['id']==element['asset_id'])
                if 'reference_job' not in state:
                    prompt='Keep the same safe silhouette, front camera angle and all existing objects from the reference. Change the glowing teal check-mark seal to warm amber. Preserve a genuine transparent background and complete object edges. Do not add text, lettering, floor, shadow, logos or new objects.'
                    params=dict(provider_id=QWEN_ID,prompt=prompt,mode='reference_edit',width=asset['width'],height=asset['height'],source_asset_id=asset['id'],seed=2026129600,variant_count=1,palette_mode='natural',research_acknowledged=True,visual_assignment=dict(purpose='transparent_cutout',background='transparent'))
                    task=api('POST',f'/projects/{pid}/image-tasks',json=dict(revision=p['revision'],slide_id=slide['id'],element=element,parameters=params));state['reference_job']=task['id'];save()
                else:
                    task=next(t for t in api('GET',f'/projects/{pid}/image-tasks') if t['id']==state['reference_job'])
                    if task['status'] in ('failed','interrupted','cancelled'):api('POST',f'/projects/{pid}/image-tasks/{task["id"]}/resume')
                deadline=time.monotonic()+1200
                while time.monotonic()<deadline:
                    task=next(t for t in api('GET',f'/projects/{pid}/image-tasks') if t['id']==state['reference_job'])
                    if task['status'] not in ('running','queued'):break
                    time.sleep(2)
                write_json(out/'reference-edit.json',task);assert task['status']=='completed',task
                response=c.get(f'/api/projects/{pid}/assets/images/{task["result"]["asset"]["id"]}');assert response.status_code==200
                (out/'reference-edit.png').write_bytes(response.content)
                assert api('GET','/projects/'+pid)['presentation']==p['presentation'],'Research edit must remain an unapplied proposal'
            elif args.action=='handoff':
                p=api('POST','/projects',json=dict(name='QA Gemma After Qwen Series',topic='Как проверять источники информации',slide_count=1,style='midnight'))
                run=api('POST',f'/projects/{p["id"]}/generate-text');deadline=time.monotonic()+600
                while time.monotonic()<deadline:
                    current=api('GET',f'/projects/{p["id"]}/runs')[0]
                    if current['status'] not in ('running','queued'):break
                    time.sleep(2)
                write_json(out/'gemma-handoff.json',dict(run=current,project=api('GET','/projects/'+p['id'])));assert current['status']=='completed',current
            elif args.action=='export':
                pid=state['deck']['project_id'];p=api('GET','/projects/'+pid);deck=p['presentation'];assert deck
                assert p['storyboard']['outline']==read(out/'approved-storyboard.json')
                write_json(out/'presentation-ir.json',deck)
                report=api('GET',f'/runs/{state["deck"]["run_id"]}/visual')
                for name,key in [('asset-plan','asset_plan'),('composition-reports','composition_report'),('performance-report','asset_performance'),('qa-report','qa')]:write_json(out/(name+'.json'),report[key])
                prompts=[];assets=out/'assets';assets.mkdir(exist_ok=True)
                originals=out/'original-images';originals.mkdir(exist_ok=True)
                for slide,source in zip(deck['slides'],p['storyboard']['outline']['slides']):
                    text='\n'.join(e['text'] for e in slide['elements'] if e['kind']=='text');assert source['title'] in text and all(b in text for b in source['bullets'])
                    for e in slide['elements']:
                        if e['kind']!='image':continue
                        raw=c.get(f'/api/projects/{pid}/assets/images/{e["asset_id"]}').content
                        (assets/(e['asset_id']+'.png')).write_bytes(raw);prompts.append(e.get('image_generation'))
                        trace=e.get('image_generation') or {}
                        if trace.get('job_id'):
                            job=app.state.images.get(trace['job_id'])
                            directory=app.state.store.project_dir(pid)/'image-tasks'/job.id
                            for path in directory.glob('variant-*.original.*'):(originals/(job.id+'-'+path.name)).write_bytes(path.read_bytes())
                            for path in directory.glob('variant-*.workflow.json'):(originals/(job.id+'-'+path.name)).write_bytes(path.read_bytes())
                write_json(out/'effective-prompts.json',prompts)
                pdf=c.get(f'/api/projects/{pid}/export/pdf');assert pdf.status_code==200,pdf.text[:200];(out/'presentation.pdf').write_bytes(pdf.content)
                sheet=Image.new('RGB',(1280,12*200),'#d9dce4');d=ImageDraw.Draw(sheet)
                for i,s in enumerate(deck['slides']):
                    r=c.get(f'/api/projects/{pid}/slides/{s["id"]}/preview.png');assert r.status_code==200
                    (out/f'slide-{i+1:02}.png').write_bytes(r.content);im=Image.open(io.BytesIO(r.content)).convert('RGB');im.thumbnail((640,360))
                    sheet.paste(im,(i%2*640,i//2*400+30));d.text((i%2*640+12,i//2*400+8),str(i+1),fill='#111')
                sheet.save(out/'contact-sheet.png');print('Owned 12-slide actual deck exported; visual review still required',flush=True)
        finally:
            stop.set();observer.join(timeout=8);write_json(out/(args.action+'-resource-samples.json'),samples)
            write_json(out/(args.action+'-leases.json'),app.state.pipeline.resources.observations)
            print(json.dumps(dict(action=args.action,samples=len(samples))),flush=True)

if __name__=='__main__':main()
