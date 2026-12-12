"""Phase 4.6.3: actual Gemma on the one live backend, owned QA fixtures only."""
import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path

import httpx
import psutil

ROOT = Path(__file__).resolve().parents[1]


def sha(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--case',choices=['telemetry','heldout'],required=True)
    parser.add_argument('--phase47',action='store_true');args=parser.parse_args();case=args.case
    phase='4.7' if args.phase47 else '4.6.3'
    out=ROOT/('test-results/shared-composition-core-v1' if args.phase47 else 'test-results/integration-stabilization')/('live-'+case);out.mkdir(parents=True,exist_ok=True)
    def write(name,value):(out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
    if args.phase47:
        from threading import Thread
        def sample_container():
            samples=[]
            while True:
                try:
                    raw=subprocess.check_output(['docker','stats','--no-stream','--format','{{json .}}','prezentations-backend-1'],cwd=ROOT,timeout=10)
                    samples.append({'unix':time.time(),'docker_stats':json.loads(raw),'host_available_bytes':psutil.virtual_memory().available})
                except Exception as error:samples.append({'unix':time.time(),'error':str(error)[:300]})
                write('container-samples.json',samples)
                time.sleep(2)
        Thread(target=sample_container,daemon=True).start()
    statepath=out/'state.json';state=json.loads(statepath.read_text(encoding='utf-8')) if statepath.exists() else {}
    def save():write('state.json',state)
    def snapshot(rid):
        return json.loads(subprocess.check_output(['docker','compose','exec','-T','backend','python','/tmp/read-owned-run.py',rid,'full'],cwd=ROOT))
    with httpx.Client(base_url='http://127.0.0.1:8080/api',timeout=120,trust_env=False) as c:
        def api(method,path,**kwargs):
            if method in ('PUT','DELETE','PATCH') or method=='POST' and path.startswith('/projects/'):
                assert path.split('/')[2]==state.get('project_id'),'Only this owned fixture may change'
            return c.request(method,path,**kwargs).raise_for_status().json()
        def wait_run(rid):
            deadline=time.monotonic()+1200
            while time.monotonic()<deadline:
                run=next(r for r in api('GET',f"/projects/{state['project_id']}/runs") if r['id']==rid)
                if run['status'] not in ('running','queued'):return run
                time.sleep(1)
            raise TimeoutError('Owned run exceeded twenty-minute bound')
        if not state:
            state={'projects':{p['id']:sha(api('GET','/projects/'+p['id'])) for p in api('GET','/projects')},'templates':sha(api('GET','/templates'))};save()
        if 'project_id' not in state:
            if case=='telemetry':
                fixture=json.loads((ROOT/'backend/tests/fixtures/gemma_telemetry_failure.json').read_text(encoding='utf-8'))
                brief=fixture['brief'];brief={**brief,'name':'QA Phase '+phase+' telemetry','experimental_design':'legacy'}
            else:
                brief=dict(name='QA Phase '+phase+' heldout',topic='Воспроизводимая сборка локального приложения: фиксация зависимостей, проверка SHA256 артефакта, изолированный пробный запуск, откат к проверенной версии. Четыре кратких инженерных слайда, до двух коротких пунктов на каждом. Объясни назначение проверок и их последовательность, без вымышленных показателей или результатов тестов.',audience='Инженеры локальной инфраструктуры',slide_count=4,context_tokens=16384,language='ru',style='midnight',include_images=False)
            if args.phase47 and case=='heldout':
                brief['topic']='Как проверять учебные источники: найти первоисточник, сопоставить дату и контекст, отделить факт от мнения, сохранить ссылку для повторной проверки. Четыре кратких слайда, до двух коротких пунктов на каждом. Без вымышленных цитат, чисел и организаций.'
                brief['audience']='Преподаватели и студенты'
            p=api('POST','/projects',json=brief);state['project_id']=p['id'];save()
        pid=state['project_id'];p=api('GET','/projects/'+pid);assert p['brief']['name']=='QA Phase '+phase+' '+case
        if 'design_run' not in state:
            if case=='telemetry':
                outline=json.loads((ROOT/'backend/tests/fixtures/gemma_telemetry_failure.json').read_text(encoding='utf-8'))['outline']
                if not p['storyboard']:
                    p=api('PUT',f'/projects/{pid}/storyboard',json={'revision':p['revision'],'outline':outline})
            else:
                if 'text_run' not in state:state['text_run']=api('POST',f'/projects/{pid}/storyboard/generate',json={'revision':p['revision']})['id'];save()
                text=wait_run(state['text_run']);write('text-run.json',snapshot(text['id']));assert text['status']=='completed',text
                p=api('GET','/projects/'+pid);outline=p['storyboard']['outline']
            p=api('POST',f'/projects/{pid}/storyboard/approve',json={'revision':p['revision'],'outline':outline})
            write('approved-storyboard.json',p['storyboard'])
            run=api('POST',f'/projects/{pid}/design',json={'revision':p['revision'],'design':dict(semantic_design=True,composition_engine='v2',typography_engine='v2',art_direction_engine='v1',experimental_design='kimi-editorial-v1',include_images=False,typography_profile='technological',art_direction_style='technical')})
            state['design_run']=run['id'];save()
        rid=state['design_run'];deadline=time.monotonic()+1200
        samples=json.loads((out/'samples.json').read_text(encoding='utf-8')) if (out/'samples.json').exists() else []
        last=None
        while time.monotonic()<deadline:
            run=next(r for r in api('GET',f'/projects/{pid}/runs') if r['id']==rid)
            health=c.get('/health').raise_for_status()
            samples.append(dict(unix=time.time(),health=health.status_code,stage=run['stage'],status=run['status'],host_available_bytes=psutil.virtual_memory().available));write('samples.json',samples)
            marker=(run['status'],run['stage'])
            if marker!=last:print(case,*marker,flush=True);last=marker
            if run['stage']=='experimental_design' and run['status']=='running' and not state.get('cancelled'):
                snap=snapshot(rid)
                if 0<len(snap['partial'])<p['brief']['slide_count']:
                    write('partial-before-cancel.json',snap);api('POST',f'/runs/{rid}/cancel');state['cancelled']=True;save()
            if run['status']=='cancelled' and state.get('cancelled') and not state.get('resumed'):
                api('POST',f'/runs/{rid}/resume');state['resumed']=True;save();continue
            if run['status'] not in ('running','queued','cancelled') or run['status']=='cancelled' and state.get('resumed'):break
            time.sleep(.15 if run['stage']=='experimental_design' else 1)
        final=snapshot(rid);write('design-run.json',final);assert run['status']=='completed',run
        if args.phase47:
            assert final['artifacts']['shared_composition_contract']['engine_revision']=='shared-measured-composition.v1'
            assert all(r['shared_core']['version']=='shared-measured-composition.v1' for r in final['artifacts']['composition_report'])
        p=api('GET','/projects/'+pid);write('presentation-ir.json',p['presentation']);write('final-project.json',p)
        report=api('GET',f'/runs/{rid}/visual')['experimental_design_report'];write('editorial-report.json',report)
        if state.get('cancelled'):
            old=json.loads((out/'partial-before-cancel.json').read_text(encoding='utf-8'))['partial']
            assert all(report['slides'][i]==v['report'] for i,v in enumerate(old)),'Completed prefix recomputed'
        for kind in ('pdf','html'):(out/f'presentation.{kind}').write_bytes(c.get(f'/projects/{pid}/export/{kind}').raise_for_status().content)
        for i,slide in enumerate(p['presentation']['slides']):
            (out/f'slide-{i+1:02d}.png').write_bytes(c.get(f'/projects/{pid}/slides/{slide["id"]}/preview.png').raise_for_status().content)
        original={k:sha(api('GET','/projects/'+k))==v for k,v in state['projects'].items()}
        assert all(original.values()) and sha(api('GET','/templates'))==state['templates']
        write('verification.json',dict(provider=run['provider'],model=run['model'],real_partial_cancel_resume=bool(state.get('cancelled') and state.get('resumed')),user_projects_identical=original,templates_identical=True,image_generation_calls=0,all_health_200=all(s['health']==200 for s in samples)))
        print(case,'real Gemma completed; actual partial resume',state.get('resumed',False),flush=True)


if __name__=='__main__':main()
