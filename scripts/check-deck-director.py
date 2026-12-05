"""Real paired whole-deck acceptance through the ONE running application backend.

Sequential baseline (Phase 4.3) and candidate. Exact named owned projects only;
checkpoints allow resume, originals/templates/instances are hashed read-only.
No image generation endpoint is used. Retain raw artifacts and PDFs before cleanup.
"""
import argparse,hashlib,importlib.util,json,sys,time
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app.core import write_json
from director_fixtures import stories,unseen_story,final_unseen_story

def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def helpers():
    s=importlib.util.spec_from_file_location('composition_pilot',ROOT/'scripts/check-composition-pilot.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--url',default='http://127.0.0.1:8080');ap.add_argument('--output',type=Path,default=ROOT/'test-results/deck-director-v1');ap.add_argument('--cleanup',action='store_true');ap.add_argument('--heldout',action='store_true');ap.add_argument('--final-heldout',action='store_true');args=ap.parse_args()
    root=args.output;root.mkdir(exist_ok=True,parents=True);state_path=root/'real-state.json';state=json.loads(state_path.read_text(encoding='utf-8')) if state_path.exists() else {}
    def save():write_json(state_path,state)
    with httpx.Client(base_url=args.url+'/api',timeout=300,trust_env=False) as c:
        def api(method,path,**kw):
            r=c.request(method,path,**kw);r.raise_for_status();return r.json()
        def models():
            r=httpx.get('http://127.0.0.1:1234/api/v1/models',timeout=15,trust_env=False);r.raise_for_status();return {m['key']:m.get('loaded_instances',[]) for m in r.json()['models']}
        assert api('GET','/health')['provider']=='lmstudio','Actual installed LM Studio required'
        if not state:
            state.update(user_projects={p['id']:digest(api('GET','/projects/'+p['id'])) for p in api('GET','/projects')},
                templates=digest(api('GET','/templates')),trash=digest(api('GET','/projects?trashed=true')),instances_before=models(),cases={})
            save()
        if args.cleanup:
            for entry in state['cases'].values():
                if entry.get('cleaned'):continue
                pid=entry['project_id'];p=api('GET','/projects/'+pid);assert p['brief']['name']==entry['name']
                assert not any(r['status'] in ('running','queued') for r in api('GET',f'/projects/{pid}/runs'))
                p=api('DELETE',f'/projects/{pid}?revision={p["revision"]}');api('DELETE',f'/projects/{pid}/permanent?revision={p["revision"]}');entry['cleaned']=True;save()
            print('Exact owned QA projects cleaned');return
        data={'unseen_final':final_unseen_story()} if args.final_heldout else {'unseen':unseen_story()} if args.heldout else stories()
        for key,case in data.items():
            folder=root/key;folder.mkdir(exist_ok=True);source=case['outline'].model_dump(mode='json');source_path=folder/'approved-storyboard.json'
            if source_path.exists():assert json.loads(source_path.read_text(encoding='utf-8'))==source
            else:write_json(source_path,source)
            write_json(folder/'fixture-manifest.json',dict(sha256=digest(source),held_out=case['held_out'],source='authored whole story, not model output',used_by_rules=False))
        for key,case in data.items():
            for mode in (('candidate',) if args.heldout or args.final_heldout else ('baseline','candidate')):
                entry_key=key+'/'+mode;folder=root/key/mode;folder.mkdir(parents=True,exist_ok=True)
                if entry_key not in state['cases']:
                    name='QA Deck Director '+entry_key
                    p=api('POST','/projects',json=dict(name=name,topic=case['title'],audience='Обучающаяся команда',style='midnight',slide_count=len(case['outline'].slides),context_tokens=16384))
                    state['cases'][entry_key]=dict(project_id=p['id'],name=name);save()
                if state['cases'][entry_key].get('cleaned'):
                    raise ValueError('This evidence archive has been cleaned. Use --output with a fresh directory for a new independent study.')
                entry=state['cases'][entry_key];pid=entry['project_id'];p=api('GET','/projects/'+pid);assert p['brief']['name']==entry['name']
                if entry.get('failed_baseline'):
                    print(json.dumps(dict(case=entry_key,failed_baseline=True,notice='Unpublished draft must be collected separately')),flush=True);continue
                source=case['outline'].model_dump(mode='json')
                if not p.get('storyboard'):
                    p=api('PUT',f'/projects/{pid}/storyboard',json=dict(revision=p['revision'],outline=source))
                    p=api('POST',f'/projects/{pid}/storyboard/approve',json=dict(revision=p['revision'],outline=source))
                if not entry.get('run_id'):
                    r=api('POST',f'/projects/{pid}/design',json=dict(revision=p['revision'],design=dict(style='midnight',semantic_design=True,composition_engine='v2',typography_engine='v2',typography_profile='educational',art_direction_engine='v1',art_direction_style={'educational':'educational','technical':'technical','corporate':'corporate'}.get(key,'corporate'),deck_director='v1' if mode=='candidate' else 'legacy',include_images=True,image_policy='auto',vision_review=False)))
                    entry['run_id']=r['id'];save()
                def current():return next(r for r in api('GET',f'/projects/{pid}/runs') if r['id']==entry['run_id'])
                r=current()
                if r['status'] in ('failed','cancelled','interrupted'):api('POST',f'/runs/{r["id"]}/resume')
                if not entry.get('completed'):
                    with helpers().ResourceSample() as resources:
                        deadline=time.monotonic()+3600;last=None
                        while time.monotonic()<deadline:
                            r=current();marker=(r['status'],r['stage'],r['progress'])
                            if marker!=last:print(json.dumps(dict(case=entry_key,status=marker[0],stage=marker[1],progress=marker[2])),flush=True);last=marker
                            if r['status'] not in ('running','queued'):break
                            time.sleep(2)
                    entry.setdefault('attempt_resources',[]).append(resources.report)
                    entry.setdefault('attempt_results',[]).append(dict(status=r['status'],stage=r['stage'],error=r.get('error'),resources=resources.report));save()
                    report=api('GET',f'/runs/{r["id"]}/visual');write_json(folder/'visual-report.json',report)
                    tokens=api('GET',f'/runs/{r["id"]}/plan');write_json(folder/'token-metrics.json',tokens)
                    if mode=='baseline' and r['status']=='failed' and r['stage']=='compose':
                        entry['failed_baseline']=True;write_json(folder/'baseline-failure.json',r);save()
                        print(json.dumps(dict(case=entry_key,failed_baseline=True,error=r['error'])),flush=True);continue
                    assert r['status']=='completed',r
                    p=api('GET','/projects/'+pid);assert p['storyboard']['outline']==source
                    for slide,original in zip(p['presentation']['slides'],source['slides']):
                        text='\n'.join(e['text'] for e in slide['elements'] if e['kind']=='text');assert original['title'] in text and all(b in text for b in original['bullets'])
                    write_json(folder/'presentation-ir.json',p['presentation']);write_json(folder/'performance-report.json',dict(resources=entry['attempt_resources'],metrics=tokens['metrics'],global_planning=report.get('deck_visual_telemetry'),composition_seconds=sum(row['seconds'] for row in report['composition_report']),gpu_peak_bytes=None))
                    fonts={}
                    (folder/'fonts').mkdir(exist_ok=True)
                    for fid,info in json.loads(p['presentation']['generation']['font_manifest']).items():
                        face=c.get(f'/projects/{pid}/assets/fonts/{fid}');face.raise_for_status()
                        (folder/'fonts'/(fid+'.woff2')).write_bytes(face.content)
                        fonts[fid]=dict(face=info.get('face'),family=info.get('family'),sha256=hashlib.sha256(face.content).hexdigest())
                    write_json(folder/'physical-fonts.json',fonts)
                    write_json(folder/'semantic-scenes.json',report['scenes']);write_json(folder/'composition-decisions.json',report['composition_report'])
                    if mode=='candidate':
                        plan=report['deck_visual_plan'];assert plan and len(plan['slides'])==len(source['slides'])
                        for name,value in [('deck-visual-plan',plan),('slide-visual-intents',plan['slides']),('visual-resource-plan',[dict(slide_position=s['slide_position'],**s['resource'],observed_kind=report['deck_quality_report']['slides'][i]['actual_resource']) for i,s in enumerate(plan['slides'])]),('deck-quality-report',report['deck_quality_report'])]:write_json(folder/(name+'.json'),value)
                    pdf=c.get(f'/projects/{pid}/export/pdf',timeout=150);pdf.raise_for_status();(folder/'presentation.pdf').write_bytes(pdf.content)
                    for i,slide in enumerate(p['presentation']['slides']):
                        png=c.get(f'/projects/{pid}/slides/{slide["id"]}/preview.png',timeout=90);png.raise_for_status()
                        (folder/f'slide-{i+1:02d}.png').write_bytes(png.content)
                    entry['completed']=True;save()
                print(json.dumps(dict(case=entry_key,completed=True)),flush=True)
        state['instances_after']=models();assert state['instances_before']==state['instances_after']
        state['user_projects_unchanged']=all(digest(api('GET','/projects/'+pid))==d for pid,d in state['user_projects'].items())
        assert state['user_projects_unchanged'] and digest(api('GET','/templates'))==state['templates'] and digest(api('GET','/projects?trashed=true'))==state['trash'];save()
        print('Three actual paired stories collected; inspect failed_baseline flags. No image generation requested.',flush=True)

if __name__=='__main__':main()
