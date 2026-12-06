"""Sequential, resumable local Qwen research measurements. No production writes."""
import argparse,hashlib,io,json,time
from datetime import datetime
from pathlib import Path
from uuid import uuid4
import httpx,psutil
from PIL import Image
from workflow import VERSION,build
ROOT=Path(__file__).resolve().parents[2]

def write(path,value):
 tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(path)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--case',default='01-vault-original');ap.add_argument('--width',type=int,default=768);ap.add_argument('--height',type=int,default=768);ap.add_argument('--seed',type=int);ap.add_argument('--prompt');ap.add_argument('--reference',type=Path);ap.add_argument('--label');ap.add_argument('--timeout',type=int,default=1800);ap.add_argument('--release',action='store_true');ap.add_argument('--maintenance',action='store_true');args=ap.parse_args()
 cases=json.loads(Path(__file__).with_name('prompts.json').read_text(encoding='utf-8'));case=next(c for c in cases if c['id']==args.case);index=cases.index(case)
 seed=args.seed if args.seed is not None else 2026120600+index;prompt=args.prompt if args.prompt is not None else case['prompt']
 label=args.label or f'{args.case}-{args.width}x{args.height}-s{seed}';assert label.replace('-','').replace('_','').isalnum()
 out=ROOT/'test-results/qwen-image21-xpu/qwen'/label;out.mkdir(parents=True,exist_ok=True);statepath=out/'state.json'
 if (out/'report.json').exists():print('Already completed '+label);return
 runtime=ROOT/'.cache/qwen-image21-pilot/runtime';server=json.loads((runtime/'server.json').read_text(encoding='utf-8-sig'));proc=psutil.Process(server['pid']);assert str(runtime).lower() in proc.exe().lower()
 assert abs(proc.create_time()-datetime.fromisoformat(server['created']).timestamp())<2,'Owned server PID/start time mismatch'
 started=time.monotonic()
 with httpx.Client(base_url='http://127.0.0.1:8189',timeout=30,trust_env=False) as c,httpx.Client(timeout=15,trust_env=False) as host:
  def get(path):return c.get(path).raise_for_status().json()
  def guard():
   if args.maintenance:
    marker=json.loads((ROOT/'.cache/qwen-image21-pilot/maintenance.json').read_text());assert marker['backend_stopped'] and not marker.get('restored')
    response=host.get('http://127.0.0.1:8080/api/system');assert response.status_code in (502,503,504),'Backend resumed during exclusive pilot'
   else:
    app=host.get('http://127.0.0.1:8080/api/system').raise_for_status().json();assert app['active_provider'] is None,'App inference active; pilot will not compete'
   rows=host.get('http://127.0.0.1:1234/api/v1/models').raise_for_status().json()['models'];assert not any(m.get('loaded_instances') for m in rows),'Loaded user/LM instance; leave untouched'
   queue=host.get('http://127.0.0.1:8188/queue').raise_for_status().json();assert not queue.get('queue_running') and not queue.get('queue_pending'),'SDXL queue occupied'
  guard();stats=get('/system_stats');assert stats['devices'][0]['type']=='xpu'
  # Files must have been fully size/hash verified before this runner admits them.
  manifest=json.loads((ROOT/'.cache/qwen-image21-pilot/download-manifest.json').read_text());assert len(manifest)==3 and all(f['verified'] and Path(f['path']).stat().st_size==f['bytes'] for f in manifest)
  if statepath.exists():
   state=json.loads(statepath.read_text());assert state['prompt']==prompt and state['width']==args.width and state['height']==args.height and state['seed']==seed
  else:
   queue=get('/queue');assert not queue.get('queue_running') and not queue.get('queue_pending')
   reference=None
   if args.reference:
    raw=args.reference.read_bytes();im=Image.open(io.BytesIO(raw));assert im.size==(args.width,args.height),'Reference edit preserves its actual size'
    reference='lps-pilot-'+uuid4().hex+'.png';c.post('/upload/image',files={'image':(reference,raw,'image/png')},data={'overwrite':'false','type':'input'}).raise_for_status();(out/'reference.png').write_bytes(raw)
   graph=build(prompt,args.width,args.height,seed,'pilot/'+label,reference);write(out/'workflow.json',graph)
   result=c.post('/prompt',json=dict(prompt=graph,client_id='lps-qwen-pilot-'+uuid4().hex)).raise_for_status().json();assert not result.get('node_errors'),result
   state=dict(prompt_id=result['prompt_id'],version=VERSION,prompt=prompt,width=args.width,height=args.height,seed=seed,submitted_unix=time.time(),process_pid=server['pid'],stats_before=stats,reference=reference);write(statepath,state)
  samples=json.loads((out/'samples.json').read_text()) if (out/'samples.json').exists() else [];observer_id=uuid4().hex;low_since=None;next_guard=0;history=None
  try:
   while time.monotonic()-started<args.timeout:
    now=time.monotonic()
    if now>=next_guard:guard();next_guard=now+15
    memory=psutil.virtual_memory();v=get('/system_stats')['devices'];tree=[]
    for member in [proc,*proc.children(recursive=True)]:
     try:
      mi=member.memory_info();tree.append(dict(pid=member.pid,rss=mi.rss,private=getattr(mi,'private',None)))
     except psutil.NoSuchProcess:pass
    samples.append(dict(seconds=round(now-started,3),observer_id=observer_id,observed_unix=time.time(),available_ram_bytes=memory.available,process_rss_bytes=sum(p['rss'] for p in tree),process_private_bytes=sum(p['private'] or 0 for p in tree),process_tree=tree,devices=v));write(out/'samples.json',samples)
    if memory.available<384*1024**2:low_since=low_since or now
    else:low_since=None
    if low_since and now-low_since>15:raise RuntimeError('Sustained low host RAM; bounded pilot stopped')
    h=get('/history/'+state['prompt_id']).get(state['prompt_id'])
    if h:
     history=h;write(out/'history.json',h)
     if h.get('status',{}).get('completed') or h.get('status',{}).get('status_str')=='error':break
    time.sleep(2)
   if not history or not history.get('status',{}).get('completed'):raise RuntimeError('Prompt failed or timed out; inspect saved history/log')
   images=history['outputs']['10']['images'];assert len(images)==1
   raw=c.get('/view',params=images[0]).raise_for_status().content;im=Image.open(io.BytesIO(raw));im.load();assert im.size==(args.width,args.height),(im.size,args.width,args.height)
   (out/'image.png').write_bytes(raw);alpha=im.getchannel('A') if 'A' in im.getbands() else None
   alpha_report=dict(mode=im.mode,native_alpha=alpha is not None,min=alpha.getextrema()[0] if alpha else None,max=alpha.getextrema()[1] if alpha else None,fully_transparent_pixels=alpha.histogram()[0] if alpha else 0,partially_transparent_pixels=sum(alpha.histogram()[1:255]) if alpha else 0,postprocessed=False)
   messages=history['status'].get('messages',[]);times={m[0]:m[1].get('timestamp') for m in messages if isinstance(m,list) and isinstance(m[1],dict)}
   elapsed=(times['execution_success']-times['execution_start'])/1000 if times.get('execution_success') and times.get('execution_start') else None
   report=dict(state=state,actual_server_execution_seconds=elapsed,observed_wait_seconds=round(time.monotonic()-started,3),parameters=dict(steps=8,cfg=1,sampler='euler',batch_size=1,schedule='official saved Turbo sigmas; terminal zero',cache='node cache disabled; model residency may be warm',vae_device='cpu'),alpha=alpha_report,sha256=hashlib.sha256(raw).hexdigest(),measurements=dict(samples=len(samples),interval_seconds=2,peak_process_tree_rss_bytes=max(s['process_rss_bytes'] for s in samples),peak_process_tree_private_bytes=max(s['process_private_bytes'] for s in samples),minimum_available_ram_bytes=min(s['available_ram_bytes'] for s in samples),sampled_max_torch_vram_reserved_bytes=max(d.get('torch_vram_total',0) for s in samples for d in s['devices']),sampled_max_vram_unavailable_bytes=max(d['vram_total']-d['vram_free'] for s in samples for d in s['devices']),note='Polled peak is a lower bound; process tree includes Windows venv launcher and child, RSS includes mapped/shared pages and is not unique physical RAM; XPU device in actual server statistics. CPU VAE is explicit, not full-XPU inference.'),stats_after=get('/system_stats'))
   write(out/'report.json',report);print(json.dumps(dict(label=label,seconds=elapsed,alpha=alpha_report,measurements=report['measurements'])),flush=True)
  except Exception as error:
   write(out/'error.json',dict(type=type(error).__name__,message=str(error),seconds=time.monotonic()-started));queue=get('/queue');owned_running=any(v[1]==state['prompt_id'] for v in queue.get('queue_running',[]))
   if owned_running:c.post('/interrupt',json={'prompt_id':state['prompt_id']}).raise_for_status()
   elif any(v[1]==state['prompt_id'] for v in queue.get('queue_pending',[])):c.post('/queue',json={'delete':[state['prompt_id']]}).raise_for_status()
   raise
  finally:
   if args.release:
    queue=get('/queue')
    if not queue.get('queue_running') and not queue.get('queue_pending'):
     before=get('/system_stats');c.post('/free',json=dict(unload_models=True,free_memory=True)).raise_for_status();time.sleep(2);write(out/'release.json',dict(before=before,after=get('/system_stats')))

if __name__=='__main__':main()
