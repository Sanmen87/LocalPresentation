"""Actual local Gemma art/reference pilot; owned fixtures, no new models/assets generated."""
import argparse,hashlib,importlib.util,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'));sys.path.insert(0,str(ROOT/'backend/tests'))
from app.core import write_json
from typography_fixture import typography_fixture

def helpers():
    s=importlib.util.spec_from_file_location('composition_pilot',ROOT/'scripts/check-composition-pilot.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def real(args):
    """Six actual Gemma scenes/specs/reviews through the app's single GPU manager."""
    import httpx
    root=args.output/'real';root.mkdir(parents=True,exist_ok=True);path=root/'state.json'
    state=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    def save():write_json(path,state)
    outline,_,_=typography_fixture();outline=type(outline)(slides=[outline.slides[i] for i in [6,4,2,7,10,9]])
    with httpx.Client(base_url=args.url+'/api',timeout=360,trust_env=False) as c:
        def api(method,url,**kw):
            r=c.request(method,url,**kw);r.raise_for_status();return r.json()
        def digest(data):return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        def models():
            r=httpx.get('http://127.0.0.1:1234/api/v1/models',timeout=10,trust_env=False);r.raise_for_status();return {m['key']:m.get('loaded_instances',[]) for m in r.json()['models']}
        assert api('GET','/health')['provider']=='lmstudio'
        if not state:
            state.update(user_projects={p['id']:digest(api('GET','/projects/'+p['id'])) for p in api('GET','/projects')},trash=digest(api('GET','/projects?trashed=true')),templates=digest(api('GET','/templates')),instances_before=models())
            p=api('POST','/projects',json=dict(name='QA Art Direction Gemma',topic='Isolated actual typography acceptance',style='midnight',slide_count=6,context_tokens=16384));state['project_id']=p['id'];save()
        pid=state['project_id'];p=api('GET',f'/projects/{pid}');assert p['brief']['name']=='QA Art Direction Gemma'
        if args.cleanup:
            assert not any(r['status'] in ('running','queued') for r in api('GET',f'/projects/{pid}/runs'))
            p=api('DELETE',f'/projects/{pid}?revision={p["revision"]}');api('DELETE',f'/projects/{pid}/permanent?revision={p["revision"]}');state['cleaned']=True;save();print('Owned typography pilot removed');return
        if not state.get('reference_id'):
            data=Path('C:/Users/m.sarov/Downloads/II-bez-magii.pdf').read_bytes()
            row=api('POST',f'/projects/{pid}/files?revision={p["revision"]}&name=owned-gamma-reference.pdf&role=reference',content=data,headers={'Content-Type':'application/pdf'})
            state['reference_id']=row['id'];save();p=api('GET',f'/projects/{pid}')
        if not state.get('reference_analyzed'):
            row=api('POST',f'/projects/{pid}/files/{state["reference_id"]}/analyze',json=dict(revision=p['revision'],page=10,art_direction=True))
            assert row['analysis']['observation']['art_direction'];write_json(root/'reference-observation.json',row)
            cached=api('POST',f'/projects/{pid}/files/{state["reference_id"]}/analyze',json=dict(revision=row['project_revision'],page=10,art_direction=True));assert cached['cached']
            state['reference_analyzed']=True;save();p=api('GET',f'/projects/{pid}')
        if not p.get('style_profile'):
            profile=api('POST',f'/projects/{pid}/style-profile/derive?revision={p["revision"]}');profile.update(apply_palette=False,apply_typography=False)
            p=api('PUT',f'/projects/{pid}/style-profile',json=dict(revision=p['revision'],profile=profile))
        if not p.get('storyboard'):
            p=api('PUT',f'/projects/{pid}/storyboard',json={'revision':p['revision'],'outline':outline.model_dump(mode='json')})
            p=api('POST',f'/projects/{pid}/storyboard/approve',json={'revision':p['revision'],'outline':outline.model_dump(mode='json')})
        if not state.get('run_id'):
            run=api('POST',f'/projects/{pid}/design',json={'revision':p['revision'],'design':dict(style='midnight',semantic_design=True,composition_engine='v2',typography_engine='v2',typography_profile='educational',art_direction_engine='v1',art_direction_style='technical',include_images=False,vision_review=True)})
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
        project=api('GET',f'/projects/{pid}');deck=project['presentation'];assert deck['generation']['composition_version']=='2.2' and deck['generation']['art_direction_version']=='1.0' and project['storyboard']['outline']==outline.model_dump(mode='json')
        for s,o in zip(deck['slides'],outline.slides):
            text='\n'.join(e['text'] for e in s['elements'] if e['kind']=='text');assert o.title in text and all(b in text for b in o.bullets)
        write_json(root/'presentation.json',deck);write_json(root/'typography-decisions.json',[r['typography_decisions'] for r in report['composition_report']]);write_json(root/'quality-report.json',report['qa'])
        pdf=c.get(f'/projects/{pid}/export/pdf',timeout=120);pdf.raise_for_status();(root/'typography-v2.pdf').write_bytes(pdf.content)
        state['concurrent_user_changes']=[key for key,d in state['user_projects'].items() if digest(api('GET','/projects/'+key))!=d]
        assert digest(api('GET','/templates'))==state['templates'] and digest(api('GET','/projects?trashed=true'))==state['trash']
        state.update(completed=True,instances_after=models(),user_data_unchanged=not state.get('concurrent_user_changes'))
        assert state['instances_before']==state['instances_after'];save()
        print(json.dumps(dict(completed=True,slides=6,text_preserved=True,calls=len(metrics['metrics']['calls']),resources=resources.report)),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--url',default='http://127.0.0.1:8080');p.add_argument('--output',type=Path,default=ROOT/'test-results/art-direction-v1');p.add_argument('--cleanup',action='store_true');real(p.parse_args())
