"""CPU/XPU/tile/offload measurements through the one RUNNING application queue.

No /prompt submissions or model unloads from this process. The hidden reviewed
study adapter owns execution/release via normal ImageJobs and ResourceManager.
Only its separate idle Comfy process can be stopped with --stop.
"""
import argparse,io,json,time
from datetime import datetime
from pathlib import Path
import httpx,psutil
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def write(path,value):
    temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8');temporary.replace(path)
def public_stats(stats):return dict(system={k:v for k,v in stats.get('system',{}).items() if k!='argv'},devices=stats.get('devices'))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--tiled',action='store_true');ap.add_argument('--encoder-cpu',action='store_true');ap.add_argument('--seed',type=int,default=2026120600);ap.add_argument('--timeout',type=int,default=1200);ap.add_argument('--stop',action='store_true');args=ap.parse_args()
    study=ROOT/'.cache/image-engine-v2-study';server=read(study/'server.json');proc=psutil.Process(server['pid'])
    assert abs(proc.create_time()-datetime.fromisoformat(server['created']).timestamp())<2 and str(ROOT/'.cache/qwen-image21-pilot/runtime').lower() in proc.exe().lower()
    token=(study/'owner-token.txt').read_text().strip();assert len(token)==32
    outroot=ROOT/'test-results/image-engine-v2/resource-study';outroot.mkdir(parents=True,exist_ok=True)
    label=server['vae']+('-tiled' if args.tiled else '-full')+('-encoder-cpu' if args.encoder_cpu else '-encoder-default')+('-nommap' if server.get('disable_mmap') else '')+f'-s{args.seed}'
    out=outroot/label;out.mkdir(exist_ok=True)
    statepath=outroot/'web-state.json';state=read(statepath) if statepath.exists() else {}
    with httpx.Client(base_url='http://127.0.0.1:8080/api',timeout=90,trust_env=False) as app,httpx.Client(base_url='http://127.0.0.1:8190',timeout=15,trust_env=False) as comfy:
        def api(method,path,**kw):
            r=app.request(method,path,**kw);r.raise_for_status();return r.json()
        def get(path):return comfy.get(path).raise_for_status().json()
        assert api('GET','/health')['status']=='ok','The web backend stays running'
        stats_before=get('/system_stats');assert any(str(arg).replace('\\','/').endswith('/lps-owned-'+token) for arg in stats_before['system']['argv'])
        queue=get('/queue')
        if args.stop:
            assert not queue.get('queue_running') and not queue.get('queue_pending'),'Do not stop a busy study server'
            if state.get('project_id'):assert not any(t['status'] in ('queued','running') or t.get('remote_unconfirmed') for t in api('GET',f'/projects/{state["project_id"]}/image-tasks'))
            children=proc.children(recursive=True)
            for child in reversed(children):child.terminate()
            proc.terminate();psutil.wait_procs([proc,*children],timeout=10)
            print('Exact owned idle study process stopped; web backend and primary Qwen left running');return
        if (out/'report.json').exists():print('Already recorded '+label);return
        if 'project_id' not in state:
            p=api('POST','/projects',json=dict(name='QA Isolated Qwen Resource Study',topic='Closed CPU/XPU/tile/offload experiment',slide_count=1,style='midnight'))
            state['project_id']=p['id'];state['jobs']={};write(statepath,state)
            # Use a normal native built-in preview to obtain complete editable IR.
            deck=api('POST','/design-presets/midnight/preview',json={'design':{'include_images':True}});deck['project_id']=p['id'];deck['slides']=deck['slides'][:1]
            if not any(e['kind']=='image' for e in deck['slides'][0]['elements']):
                from uuid import uuid4
                deck['slides'][0]['elements'].append(dict(id=str(uuid4()),kind='image',x=760,y=220,width=420,height=380,image_prompt='A conceptual vault'))
            api('PUT',f'/projects/{p["id"]}/presentation',json=dict(revision=p['revision'],presentation=deck))
        pid=state['project_id'];p=api('GET','/projects/'+pid);assert p['brief']['name']=='QA Isolated Qwen Resource Study'
        slide=p['presentation']['slides'][0];element=next(e for e in slide['elements'] if e['kind']=='image')
        prompt=read(ROOT/'scripts/qwen-image21/prompts.json')[0]['prompt']
        params=dict(provider_id='qwen-image21-study',prompt=prompt,width=768,height=768,seed=args.seed,palette_mode='natural',research_acknowledged=True,vae_device=server['vae'],tiled=args.tiled,encoder_device='cpu' if args.encoder_cpu else 'default',disable_mmap=bool(server.get('disable_mmap')))
        started=time.time();samples=[];low_since=None
        logpath=study/f'server-{server["vae"]}.err.log';log_offset=logpath.stat().st_size if logpath.exists() else 0
        if label not in state['jobs']:
            task=api('POST',f'/projects/{pid}/image-tasks',json=dict(revision=p['revision'],slide_id=slide['id'],element=element,parameters=params));state['jobs'][label]=task['id'];write(statepath,state)
        tid=state['jobs'][label];task=next(t for t in api('GET',f'/projects/{pid}/image-tasks') if t['id']==tid)
        if task['status'] in ('failed','cancelled','interrupted'):api('POST',f'/projects/{pid}/image-tasks/{tid}/resume')
        while time.time()-started<args.timeout:
            health=api('GET','/health');task=next(t for t in api('GET',f'/projects/{pid}/image-tasks') if t['id']==tid)
            physical=psutil.virtual_memory();telemetry_error=None
            try:
                stats=get('/system_stats');members=[proc,*proc.children(recursive=True)];mem=[v.memory_info() for v in members]
            except (httpx.HTTPError,psutil.Error) as error:
                stats={'devices':[]};mem=[];telemetry_error=type(error).__name__
            samples.append(dict(unix=time.time(),backend_health=health['status'],host_available_bytes=physical.available,cpu_percent=psutil.cpu_percent(),qwen_tree_rss_bytes=sum(v.rss for v in mem),qwen_tree_private_bytes=sum(getattr(v,'private',0) for v in mem),devices=stats['devices'],stage=task['stage'],telemetry_error=telemetry_error))
            write(out/'samples.json',samples)
            if physical.available<384*1024**2:low_since=low_since or time.time()
            else:low_since=None
            if low_since and time.time()-low_since>15:
                api('POST',f'/projects/{pid}/image-tasks/{tid}/cancel');break
            if task['status'] not in ('running','queued'):break
            time.sleep(2)
        else:api('POST',f'/projects/{pid}/image-tasks/{tid}/cancel')
        task=next(t for t in api('GET',f'/projects/{pid}/image-tasks') if t['id']==tid);finished=time.time();write(out/'image-task.json',task)
        try:histories=get('/history?max_items=20')
        except httpx.HTTPError:histories={}
        history=next((v for v in histories.values() if v.get('prompt',[None,None,{}])[2].get('10',{}).get('inputs',{}).get('filename_prefix')=='pilot/'+tid+'-v1'),None)
        write(out/'history.json',history)
        if history:write(out/'workflow.json',history['prompt'][2])
        events=[]
        if Path(server['events']).exists():
            for line in Path(server['events']).read_text().splitlines():
                try:
                    event=json.loads(line)
                    if started<=event['unix']<=finished:events.append(event)
                except (ValueError,KeyError):pass
        write(out/'events.json',events)
        with logpath.open('rb') as log:log.seek(log_offset);raw_log=log.read().decode('utf-8',errors='replace')
        (out/'comfy.log').write_text(raw_log,encoding='utf-8')
        nodes=[v for v in events if v.get('event') in ('executing','execution_success','execution_error')];intervals=[]
        for first,last in zip(nodes,nodes[1:]):
            if first.get('node'):intervals.append(dict(node=first['node'],class_type=history['prompt'][2].get(str(first['node']),{}).get('class_type') if history else None,seconds=last['monotonic']-first['monotonic']))
        error=task.get('error')
        if task['status']=='completed':
            asset=task['result']['asset'];raw=app.get(f'/projects/{pid}/assets/images/{asset["id"]}').raise_for_status().content
            assert Image.open(io.BytesIO(raw)).size==(768,768);(out/'image.png').write_bytes(raw)
            trace=task['result']['patch']['image_generation'];assert trace['prompt']==trace['effective_prompt']==prompt
        try:stats_after=public_stats(get('/system_stats'))
        except httpx.HTTPError:stats_after={'unavailable':True}
        report=dict(label=label,prompt=prompt,job_id=tid,status=task['status'],error=error,parameters=params,observed_seconds=finished-started,stats_before=public_stats(stats_before),stats_after=stats_after,
            node_wall_intervals=intervals,model_transfers=[v for v in events if v['kind'].startswith('load_models_gpu')],unload_intervals=[v for v in events if v['kind'].startswith('unload_all_models')],
            automatic_tiled_fallback='retrying with tiled' in raw_log.lower() or 'tiled vae decoding' in raw_log.lower(),backend_stayed_running=all(v['backend_health']=='ok' for v in samples),
            sampled_peak_torch_reserved_bytes=max((d['torch_vram_total'] for v in samples for d in v['devices']),default=None),sampled_peak_rss_bytes=max((v['qwen_tree_rss_bytes'] for v in samples),default=None),sampled_peak_private_bytes=max((v['qwen_tree_private_bytes'] for v in samples),default=None),
            limitations=['Host-observed intervals, not GPU kernel timings. Model-transfer intervals overlap node wall times.','Two-second sampled peaks are lower bounds. PyTorch reservation is not total device VRAM.','Private commit differs from physical RAM; RSS includes shared/mapped pages.','Single-run optimization measurements are exploratory; no general speedup/leak claim.','Production Qwen flags/workflow remain unchanged; all execution/release went through existing web ImageJobs.'])
        write(out/'report.json',report);print(json.dumps(dict(label=label,status=task['status'],error=error,seconds=report['observed_seconds'],backend_stayed_running=report['backend_stayed_running'])),flush=True)
        if task['status']!='completed':raise SystemExit(1)

if __name__=='__main__':main()
