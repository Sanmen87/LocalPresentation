"""Real Gemma/HTTP/partial-resume check through the ONE running application.

All mutations are scoped to a recorded owned QA project; no image inference,
backend stop, second scheduler or direct SQLite writes.
"""
import argparse,hashlib,json,subprocess,time
from pathlib import Path
import httpx,psutil

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-results/kimi-independent-review/web';OUT.mkdir(parents=True,exist_ok=True)
def write(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(v):return hashlib.sha256(json.dumps(v,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def snapshot(rid,full=False):
    cmd=['docker','compose','exec','-T','backend','python','/tmp/read-owned-run.py',rid]
    if full:cmd.append('full')
    return json.loads(subprocess.check_output(cmd,cwd=ROOT))

def main():
    global OUT
    parser=argparse.ArgumentParser();parser.add_argument('--case',choices=['telemetry','park'],default='telemetry');args=parser.parse_args()
    park=args.case=='park';count=3 if park else 6;name='QA Phase 4.6.2 Park' if park else 'QA Phase 4.6.2 Telemetry'
    if park:OUT=ROOT/'test-results/kimi-independent-review/web-park';OUT.mkdir(parents=True,exist_ok=True)
    statepath=OUT/'state.json';state=json.loads(statepath.read_text(encoding='utf-8')) if statepath.exists() else {}
    with httpx.Client(base_url='http://127.0.0.1:8080/api',timeout=120,trust_env=False) as c:
        def api(method,path,**kwargs):
            if method in ('PUT','DELETE','PATCH') or method=='POST' and path.startswith('/projects/'):
                assert path.split('/')[2]==state.get('project_id'),'Only this owned fixture may change'
            r=c.request(method,path,**kwargs);r.raise_for_status();return r.json()
        def save():write('state.json',state)
        if not state:
            state=dict(projects={p['id']:sha(api('GET','/projects/'+p['id'])) for p in api('GET','/projects')},templates=sha(api('GET','/templates')));save()
        if 'project_id' not in state:
            topic='Наблюдение за птицами в городском парке. Три коротких слайда: спокойное наблюдение без вмешательства, запись только увиденного, предложение повторить наблюдение. Без вымышленных результатов и чисел. На каждом слайде один короткий тезис.' if park else 'От датчика до журнала событий: локальная метеостанция. Измерение, валидация, локальная очередь, повторная доставка, идемпотентность и наблюдаемость. Шесть учебных слайдов для инженеров. Не добавляй вымышленные численные результаты.'
            p=api('POST','/projects',json=dict(name=name,topic=topic,audience='Участники учебного наблюдения' if park else 'Инженеры локальной телеметрии',slide_count=count,language='ru',style='midnight',context_tokens=16384))
            state['project_id']=p['id'];save()
        pid=state['project_id'];p=api('GET','/projects/'+pid);assert p['brief']['name']==name
        if 'text_run' not in state:
            state['text_run']=api('POST',f'/projects/{pid}/storyboard/generate',json={'revision':p['revision']})['id'];save()
        def wait_run(rid):
            deadline=time.monotonic()+1200
            while time.monotonic()<deadline:
                run=next(r for r in api('GET',f'/projects/{pid}/runs') if r['id']==rid)
                if run['status'] not in ('running','queued'):return run
                time.sleep(1)
            raise TimeoutError('Owned QA run exceeded 20-minute bound')
        run=wait_run(state['text_run']);write('text-run.json',snapshot(run['id'],True));assert run['status']=='completed',run
        p=api('GET','/projects/'+pid)
        if 'design_run' not in state:
            p=api('POST',f'/projects/{pid}/storyboard/approve',json=dict(revision=p['revision'],outline=p['storyboard']['outline']))
            write('approved-storyboard.json',p['storyboard'])
            run=api('POST',f'/projects/{pid}/design',json=dict(revision=p['revision'],design=dict(semantic_design=True,composition_engine='v2',typography_engine='v2',art_direction_engine='v1',experimental_design='kimi-editorial-v1',include_images=False,typography_profile='educational' if park else 'technological',art_direction_style='educational' if park else 'technical')))
            state['design_run']=run['id'];save()
        rid=state['design_run'];deadline=time.monotonic()+1200;samples=[];last=None
        while time.monotonic()<deadline:
            run=next(r for r in api('GET',f'/projects/{pid}/runs') if r['id']==rid)
            h=c.get('/health');h.raise_for_status();samples.append(dict(unix=time.time(),health=h.status_code,stage=run['stage'],status=run['status'],host_available_bytes=psutil.virtual_memory().available));write('samples.json',samples)
            marker=(run['status'],run['stage'])
            if marker!=last:print(json.dumps(dict(status=marker[0],stage=marker[1])),flush=True);last=marker
            if run['stage']=='experimental_design' and run['status']=='running' and not state.get('cancelled'):
                snap=snapshot(rid)
                if 0<len(snap['partial'])<count:
                    write('partial-before-cancel.json',snap);api('POST',f'/runs/{rid}/cancel');state['cancelled']=True;save()
            if run['status']=='cancelled' and state.get('cancelled') and not state.get('resumed'):
                api('POST',f'/runs/{rid}/resume');state['resumed']=True;save();continue
            if run['status'] not in ('running','queued','cancelled') or run['status']=='cancelled' and state.get('resumed'):break
            time.sleep(.15 if run['stage']=='experimental_design' else 1)
        final=snapshot(rid,True);write('design-run.json',final);assert run['status']=='completed',run
        p=api('GET','/projects/'+pid);write('presentation-ir.json',p['presentation']);write('final-project.json',p)
        report=api('GET',f'/runs/{rid}/visual')['experimental_design_report'];write('editorial-report.json',report)
        if state.get('cancelled'):
            old=json.loads((OUT/'partial-before-cancel.json').read_text(encoding='utf-8'))['partial']
            assert all(report['slides'][i]==v['report'] for i,v in enumerate(old)),'Completed prefix was recomputed'
        for kind in ('pdf','html'):(OUT/f'presentation.{kind}').write_bytes(c.get(f'/projects/{pid}/export/{kind}').raise_for_status().content)
        original={k:sha(api('GET','/projects/'+k))==v for k,v in state['projects'].items()}
        assert all(original.values()) and sha(api('GET','/templates'))==state['templates']
        write('verification.json',dict(real_provider=run['provider'],model=run['model'],completed=True,real_partial_cancel_resume=bool(state.get('cancelled') and state.get('resumed')),all_health_200=all(s['health']==200 for s in samples),user_projects_identical=original,templates_identical=True,image_generation_calls=0))
        print('Actual Gemma E2E and owned exports completed; partial cancel/resume:',state.get('resumed',False),flush=True)

if __name__=='__main__':main()
