"""Real Qwen checks through the RUNNING web backend; no second scheduler/service stop."""
import argparse,hashlib,io,json,time
from pathlib import Path
from uuid import uuid4
import httpx,psutil
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]

def sha(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(path,value):
    temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8');temporary.replace(path)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=['single','series24','alpha','reference','reference-alpha','handoff']);args=ap.parse_args()
    out=ROOT/'test-results/image-engine-v2/web-live';out.mkdir(parents=True,exist_ok=True)
    statepath=out/'state.json';state=read(statepath) if statepath.exists() else {}
    with httpx.Client(base_url='http://127.0.0.1:8080/api',timeout=120,trust_env=False) as c:
        def api(method,path,**kw):
            if method in ('PUT','PATCH','DELETE') or method=='POST' and path.startswith('/projects/'):
                target=path.split('/')[2]
                assert target in {state.get('project_id'),state.get('handoff_project')},'QA mutations may address only recorded owned projects'
            r=c.request(method,path,**kw);r.raise_for_status();return r.json()
        def save():write(statepath,state)
        if not state:
            state=dict(projects={p['id']:sha(api('GET','/projects/'+p['id'])) for p in api('GET','/projects')},templates=sha(api('GET','/templates')));save()
        catalog=api('GET','/image-providers?refresh=true');assert catalog['default']=='qwen-image21-turbo'
        qwen=next(p for p in catalog['providers'] if p['id']==catalog['default']);assert qwen['status']['connected'] and qwen['enabled']
        if 'project_id' not in state:
            p=api('POST','/projects',json=dict(name='QA Qwen Live Web Engine',topic='Real running-backend image acceptance',slide_count=1,style='midnight'))
            state['project_id']=p['id'];state['jobs']={};save()
            sid,eid=str(uuid4()),str(uuid4())
            deck=dict(schema_version='1.15',project_id=p['id'],title='Qwen Live Web QA',language='en',width=1280,height=720,generation={},theme=dict(name='midnight',background='#14212B',foreground='#F4F7F9',accent='#84D3C0',surface='#203743',font='Arial'),
                slides=[dict(id=sid,title='Image provider acceptance',layout='custom',notes='',source_ids=[],elements=[dict(id=str(uuid4()),kind='text',role='title',text='Security and integrity',x=64,y=52,width=1100,height=100,font_size=44,color='#F4F7F9'),dict(id=eid,kind='image',x=680,y=180,width=500,height=460,object_fit='contain',image_prompt='A conceptual vault illustration')])])
            api('PUT',f'/projects/{p["id"]}/presentation',json=dict(revision=p['revision'],presentation=deck));state.update(project_id=p['id'],jobs={});save()
        pid=state['project_id'];p=api('GET','/projects/'+pid);assert p['brief']['name']=='QA Qwen Live Web Engine'
        slide=p['presentation']['slides'][0];element=next(e for e in slide['elements'] if e['kind']=='image')
        cases=read(ROOT/'scripts/qwen-image21/prompts.json');samples=[]
        if args.action=='handoff':
            if 'handoff_project' not in state:
                q=api('POST','/projects',json=dict(name='QA Gemma Handoff Live Web',topic='Как проверять источники информации',slide_count=1,style='midnight'))
                state['handoff_project']=q['id'];save()
            qid=state['handoff_project'];q=api('GET','/projects/'+qid)
            if not api('GET',f'/projects/{qid}/runs'):api('POST',f'/projects/{qid}/storyboard/generate',json={'revision':q['revision']})
            qid=state['handoff_project'];deadline=time.monotonic()+900
            while time.monotonic()<deadline:
                health=c.get('/health');health.raise_for_status();host=psutil.virtual_memory()
                run=api('GET',f'/projects/{qid}/runs')[0]
                sample=dict(unix=time.time(),job=run['id'],backend_health=health.status_code,request_seconds=health.elapsed.total_seconds(),host_available_bytes=host.available,cpu_percent=psutil.cpu_percent(),stage=run.get('stage'))
                try:sample['qwen_devices']=httpx.get('http://127.0.0.1:8189/system_stats',timeout=5,trust_env=False).raise_for_status().json()['devices']
                except httpx.HTTPError as error:sample['telemetry_error']=type(error).__name__
                samples.append(sample);write(out/'handoff-samples.json',samples)
                if run['status'] not in ('running','queued'):break
                time.sleep(2)
            write(out/'gemma-handoff.json',dict(run=run,project=api('GET','/projects/'+qid)));assert run['status']=='completed',run
        else:
            runs=range(6) if args.action=='series24' else range(1)
            for index in runs:
                key=args.action+('-'+str(index+1) if args.action=='series24' else '')
                prompt=cases[index%len(cases)]['prompt'];count=4 if args.action=='series24' else 1
                params=dict(provider_id='qwen-image21-turbo',prompt=prompt,width=768,height=768,seed=2026120600 if args.action=='single' else 2026124500+4*index,variant_count=count,palette_mode='natural',research_acknowledged=True)
                if args.action=='alpha':
                    params.update(prompt='A single heavy brushed-metal safe with a circular vault door, visible hinges and locking bolts. One glowing teal circular check-mark seal attached to its door. Isolated complete object with a transparent background and clean alpha edges. Product photography. No floor, shadow, text, letters, labels, UI, checkerboard pattern or painted backdrop.',visual_assignment=dict(purpose='transparent_cutout',background='transparent'))
                if args.action in ('reference','reference-alpha'):
                    assert element.get('asset_id'),'Apply the single/alpha QA image first'
                    trace=element['image_generation']
                    params.update(mode='reference_edit',source_asset_id=element['asset_id'],width=trace['width'],height=trace['height'],prompt='Keep the same vault, camera angle, circular door, geometry and composition from the reference image. Change the glowing accents to warm amber and place a small gold key beside the vault. Preserve all other objects. No text or UI elements.')
                    if args.action=='reference-alpha':params.update(prompt=params['prompt']+' Keep a genuine transparent alpha background. No floor, shadow, painted backdrop or checkerboard pattern.',visual_assignment=dict(purpose='transparent_cutout',background='transparent'))
                if key not in state['jobs']:
                    task=api('POST',f'/projects/{pid}/image-tasks',json=dict(revision=p['revision'],slide_id=slide['id'],element=element,parameters=params));state['jobs'][key]=task['id'];save()
                tid=state['jobs'][key];task=next(t for t in api('GET',f'/projects/{pid}/image-tasks') if t['id']==tid)
                if task['status'] in ('failed','cancelled','interrupted'):api('POST',f'/projects/{pid}/image-tasks/{tid}/resume')
                deadline=time.monotonic()+2400;last=None
                while time.monotonic()<deadline:
                    begin=time.monotonic();health=c.get('/health');health.raise_for_status()
                    system=api('GET','/system');task=next(t for t in api('GET',f'/projects/{pid}/image-tasks') if t['id']==tid)
                    host=psutil.virtual_memory();sample=dict(unix=time.time(),job=tid,backend_health=health.status_code,request_seconds=time.monotonic()-begin,active_provider=system.get('active_provider'),host_available_bytes=host.available,cpu_percent=psutil.cpu_percent(),completed_variants=task.get('completed_variants'))
                    try:sample['qwen_devices']=httpx.get('http://127.0.0.1:8189/system_stats',timeout=5,trust_env=False).raise_for_status().json()['devices']
                    except Exception as error:sample['telemetry_error']=type(error).__name__
                    samples.append(sample);write(out/(args.action+'-samples.json'),samples)
                    marker=(task['status'],task['stage'],task.get('completed_variants'))
                    if marker!=last:print(json.dumps(dict(case=key,status=marker[0],stage=marker[1],completed_variants=marker[2],backend=health.status_code)),flush=True);last=marker
                    if task['status'] not in ('queued','running'):break
                    time.sleep(2)
                write(out/(key+'-task.json'),task);assert task['status']=='completed',task
                for v in task['result']['variants']:
                    raw=c.get(f'/projects/{pid}/assets/images/{v["asset"]["id"]}').raise_for_status().content
                    (out/(key+f'-v{v["index"]}.png')).write_bytes(raw)
                    trace=v['patch']['image_generation'];assert trace['provider_id']=='qwen-image21-turbo' and trace['steps']==8 and trace['cfg']==1
                    if args.action in ('single','series24'):assert trace['effective_prompt']==params['prompt'],'First comparison/control prompt must stay unchanged'
                if args.action in ('single','alpha'):
                    deck=p['presentation'];target=next(e for e in deck['slides'][0]['elements'] if e['id']==element['id']);target.update(task['result']['patch'])
                    p=api('PUT',f'/projects/{pid}/presentation',json=dict(revision=p['revision'],presentation=deck));element=next(e for e in p['presentation']['slides'][0]['elements'] if e['kind']=='image')
                    write(out/(args.action+'-applied-ir.json'),p['presentation']);assert api('GET','/projects/'+pid)['presentation']==p['presentation']
                    pdf=c.get(f'/projects/{pid}/export/pdf').raise_for_status().content;(out/(args.action+'.pdf')).write_bytes(pdf)
        changes=[known for known,digest in state['projects'].items() if sha(api('GET','/projects/'+known))!=digest]
        same_templates=sha(api('GET','/templates'))==state['templates']
        write(out/(args.action+'-verification.json'),dict(backend_alive_during_generation=True,health_samples=len(samples),user_projects_identical=len(state['projects'])-len(changes),observed_external_project_changes=changes,templates_identical=same_templates,qa_mutations_scoped_to_owned_projects=True,completed=True,
            note='The web remains usable. Concurrent user edits are reported, never rolled back or attributed to QA writes.'))
        print('Live backend and user-data preservation verified; actual visual review remains separate.',flush=True)

if __name__=='__main__':main()
