"""Sequential actual Gemma/SDXL acceptance on exact named owned QA projects."""
import argparse,hashlib,importlib.util,json,sys,time
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app.core import write_json

def sha(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sampler():
    s=importlib.util.spec_from_file_location('pilot',ROOT/'scripts/check-composition-pilot.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m.ResourceSample()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--url',default='http://127.0.0.1:8080');ap.add_argument('--output',type=Path,default=ROOT/'test-results/visual-assets-v1');ap.add_argument('--case',choices=['educational','technical','corporate','heldout'],default='educational');ap.add_argument('--cleanup',action='store_true');ap.add_argument('--interrupt-after-first-variant',action='store_true');args=ap.parse_args()
    root=args.output;root.mkdir(exist_ok=True,parents=True);statepath=root/'real-state.json';state=read(statepath) if statepath.exists() else {}
    with httpx.Client(base_url=args.url+'/api',timeout=300,trust_env=False) as c:
        def api(method,path,**kw):
            r=c.request(method,path,**kw);r.raise_for_status();return r.json()
        def instances():
            r=httpx.get('http://127.0.0.1:1234/api/v1/models',timeout=15,trust_env=False);r.raise_for_status();return {m['key']:m.get('loaded_instances',[]) for m in r.json()['models']}
        def save():write_json(statepath,state)
        if not state:
            state=dict(projects={p['id']:sha(api('GET','/projects/'+p['id'])) for p in api('GET','/projects')},templates=sha(api('GET','/templates')),trash=sha(api('GET','/projects?trashed=true')),instances_before=instances(),cases={});save()
        if args.cleanup:
            for entry in state['cases'].values():
                if entry.get('cleaned'):continue
                pid=entry['project_id'];p=api('GET','/projects/'+pid);assert p['brief']['name']==entry['name']
                assert not any(r['status'] in ('queued','running','awaiting_selection') for r in api('GET',f'/projects/{pid}/runs'))
                p=api('DELETE',f'/projects/{pid}?revision={p["revision"]}');api('DELETE',f'/projects/{pid}/permanent?revision={p["revision"]}');entry['cleaned']=True;save()
            print('Exact owned visual-asset QA projects cleaned');return
        key=args.case;folder=root/key;folder.mkdir(exist_ok=True)
        if key=='heldout':
            # Fresh theme not consulted while authoring spatial/art rules.
            texts=[('Полевое исследование городской среды',['Наблюдаем, как люди используют общественное пространство.']),('Сначала наблюдение, затем вывод',['Записывайте видимые действия, не приписывая прохожим мотивы.']),('Маршрут исследования',['Выберите участок.','Зафиксируйте наблюдения.','Обсудите выводы с командой.']),('Фотография и запись решают разные задачи',['Фотография сохраняет визуальный контекст.','Запись уточняет наблюдённое действие.']),('Сформулируйте проверяемый вопрос',['Выберите один вопрос для следующего наблюдения.'])]
            outline=dict(slides=[dict(title=t,purpose='Объяснить практику наблюдения',bullets=b,notes='',image_prompt='') for t,b in texts]);art='educational'
        else:outline=read(root/'phase44'/key/'approved-storyboard.json');art=key
        path=folder/'approved-storyboard.json'
        if path.exists():assert read(path)==outline
        else:write_json(path,outline)
        caps=api('GET','/images/status?refresh=true');assert caps['connected'] and not caps['mock'] and caps['provider']=='comfyui',caps
        checkpoint='sd_xl_base_1.0.safetensors';assert checkpoint in caps['checkpoints'],caps
        assert api('GET','/health')['provider']=='lmstudio'
        if key not in state['cases']:
            name='QA Visual Assets '+key;p=api('POST','/projects',json=dict(name=name,topic=outline['slides'][0]['title'],style='midnight',slide_count=len(outline['slides']),context_tokens=16384))
            state['cases'][key]=dict(project_id=p['id'],name=name);save()
        entry=state['cases'][key];assert not entry.get('cleaned'),'Use a fresh output directory';pid=entry['project_id'];p=api('GET','/projects/'+pid);assert p['brief']['name']==entry['name']
        if not p.get('storyboard'):
            p=api('PUT',f'/projects/{pid}/storyboard',json=dict(revision=p['revision'],outline=outline));p=api('POST',f'/projects/{pid}/storyboard/approve',json=dict(revision=p['revision'],outline=outline))
        if not entry.get('run_id'):
            design=dict(style='midnight',semantic_design=True,composition_engine='v2',typography_engine='v2',typography_profile='educational',art_direction_engine='v1',art_direction_style=art,deck_director='v1',include_images=True,image_policy='auto',slide_image_policies={1:'required'},vision_review=key=='heldout',
                asset_settings=dict(engine='v1',mode='assisted' if key=='heldout' else 'automatic',checkpoint=checkpoint,steps=16,variants=2,profile='conservative'))
            r=api('POST',f'/projects/{pid}/design',json=dict(revision=p['revision'],design=design));entry['run_id']=r['id'];entry['design']=design;save()
        rid=entry['run_id']
        def current():return next(r for r in api('GET',f'/projects/{pid}/runs') if r['id']==rid)
        r=current()
        if r['status'] in ('failed','cancelled','interrupted'):api('POST',f'/runs/{rid}/resume')
        if not entry.get('completed'):
            with sampler() as observation:
                end=time.monotonic()+3600;last=None
                while time.monotonic()<end:
                    r=current();marker=(r['status'],r['stage'],r['progress'])
                    if marker!=last:print(json.dumps(dict(case=key,status=r['status'],stage=r['stage'],progress=r['progress'])),flush=True);last=marker
                    if args.interrupt_after_first_variant and not entry.get('controlled_interruption') and r['stage']=='assets' and r['status']=='running':
                        current_report=api('GET',f'/runs/{rid}/visual')
                        partial=next((j for j in current_report['asset_jobs'] if j['status']=='running' and 0<j['completed_variants']<j['requested_variants']),None)
                        if partial:
                            entry['controlled_interruption']=dict(job_id=partial['id'],completed_variants=partial['completed_variants'],kind='explicit targeted cancellation of OWNED QA parent; not a simulated OOM/outage')
                            save();api('POST',f'/runs/{rid}/cancel');r=current();break
                    if r['status'] not in ('queued','running'):break
                    time.sleep(2)
            entry.setdefault('observations',[]).append(observation.report)
            entry.setdefault('attempt_results',[]).append(dict(status=r['status'],stage=r['stage'],error=r.get('error'),resources=observation.report));save()
            report=api('GET',f'/runs/{rid}/visual');metrics=api('GET',f'/runs/{rid}/plan');write_json(folder/'visual-report.json',report);write_json(folder/'token-metrics.json',metrics)
            if entry.get('controlled_interruption') and r['status']=='cancelled':
                write_json(folder/'controlled-interruption.json',dict(run=r,visual=report,resources=observation.report));print('Owned real partial-variant interruption saved; rerun to resume unchanged checkpoints.',flush=True);return
            if r['status']=='awaiting_selection':
                write_json(folder/'asset-plan.json',report['asset_plan']);write_json(folder/'image-generation-report.json',report['asset_jobs'])
                print('Assisted selection checkpoint retained; inspect variants and choose explicitly before resume.',flush=True);return
            assert r['status']=='completed',r
            p=api('GET','/projects/'+pid);assert p['storyboard']['outline']==outline
            deck=p['presentation'];assert all(e['asset_id'] for s in deck['slides'] for e in s['elements'] if e['kind']=='image')
            for slide,item in zip(deck['slides'],outline['slides']):
                text='\n'.join(e['text'] for e in slide['elements'] if e['kind']=='text');assert item['title'] in text and all(b in text for b in item['bullets'])
            for name,value in [('presentation-ir',deck),('asset-plan',report['asset_plan']),('composition-decisions',report['composition_report']),('quality-report',dict(deck=report['deck_quality_report'],assets=report['asset_quality_report'],qa=report['qa'])),('image-generation-report',report['asset_jobs']),('performance-report',dict(resources=entry['observations'],provider=metrics['metrics'],assets=report['asset_performance']))]:write_json(folder/(name+'.json'),value)
            (folder/'fonts').mkdir(exist_ok=True);fonts={}
            for fid,info in json.loads(deck['generation']['font_manifest']).items():
                response=c.get(f'/projects/{pid}/assets/fonts/{fid}');response.raise_for_status();raw=response.content;(folder/'fonts'/(fid+'.woff2')).write_bytes(raw);fonts[fid]={**info,'sha256':hashlib.sha256(raw).hexdigest()}
            write_json(folder/'physical-fonts.json',fonts)
            (folder/'assets').mkdir(exist_ok=True);manifest=[];prompts=[]
            for slide in deck['slides']:
                for e in slide['elements']:
                    if e['kind']!='image':continue
                    response=c.get(f'/projects/{pid}/assets/images/{e["asset_id"]}');response.raise_for_status();raw=response.content
                    extension='.png' if response.headers['content-type'].startswith('image/png') else '.jpg';(folder/'assets'/(e['asset_id']+extension)).write_bytes(raw)
                    manifest.append(dict(asset_id=e['asset_id'],sha256=hashlib.sha256(raw).hexdigest(),slide_id=slide['id'],element_id=e['id'],path='assets/'+e['asset_id']+extension));prompts.append(e['image_generation'])
            write_json(folder/'asset-manifest.json',manifest);write_json(folder/'effective-prompts.json',prompts)
            response=c.get(f'/projects/{pid}/export/pdf',timeout=180);response.raise_for_status();(folder/'visual-assets.pdf').write_bytes(response.content)
            renders=folder/'individual-slide-renders';renders.mkdir(exist_ok=True)
            for i,s in enumerate(deck['slides']):
                response=c.get(f'/projects/{pid}/slides/{s["id"]}/preview.png',timeout=90);response.raise_for_status();(renders/f'slide-{i+1:02d}.png').write_bytes(response.content)
            entry['completed']=True;save()
        assert all(sha(api('GET','/projects/'+pid))==digest for pid,digest in state['projects'].items())
        assert sha(api('GET','/templates'))==state['templates'] and sha(api('GET','/projects?trashed=true'))==state['trash']
        state['instances_after']=instances();assert state['instances_after']==state['instances_before'];save();print('Actual completed visual-assets deck collected; visual inspection still required.',flush=True)

if __name__=='__main__':main()
