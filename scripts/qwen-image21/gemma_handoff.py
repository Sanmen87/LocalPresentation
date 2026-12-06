"""One owned app text job proves Qwen release before actual Gemma inference."""
import json,time
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'test-results/qwen-image21-xpu/gemma-handoff';OUT.mkdir(parents=True,exist_ok=True)
def write(name,data):(OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
 with httpx.Client(timeout=60,trust_env=False) as c:
  def get(url):return c.get(url).raise_for_status().json()
  before=get('http://127.0.0.1:8189/system_stats');queue=get('http://127.0.0.1:8189/queue');assert not queue.get('queue_running') and not queue.get('queue_pending')
  # A tiny runtime context may survive unload; do not misreport it as zero.
  assert all(d['torch_vram_total']<=4*1024**2 and d['torch_vram_total']-d['torch_vram_free']<=1024**2 and d['vram_free']>=d['vram_total']*.95 for d in before['devices']);write('qwen-released-before-gemma.json',before)
  models=get('http://127.0.0.1:1234/api/v1/models');assert not any(m.get('loaded_instances') for m in models['models']);write('models-before.json',models)
  base='http://127.0.0.1:8080/api';p=c.post(base+'/projects',json=dict(name='QA Qwen Gemma GPU handoff',topic='Один слайд: локальная генерация изображений освобождает GPU перед работой текстовой модели.',slide_count=1,context_tokens=8192,include_images=False)).raise_for_status().json();pid=p['id'];write('owned-project.json',dict(id=pid,name=p['brief']['name']))
  row=c.post(base+f'/projects/{pid}/storyboard/generate',json=dict(revision=p['revision'])).raise_for_status().json();start=time.monotonic()
  while time.monotonic()-start<360:
   rows=get(base+f'/projects/{pid}/runs');run=next(v for v in rows if v['id']==row['id'])
   if run['status'] not in ['queued','running']:break
   time.sleep(2)
  write('run.json',run);assert run['status']=='completed',run
  project=get(base+'/projects/'+pid);assert project['brief']['name']=='QA Qwen Gemma GPU handoff';assert project['storyboard']['provider']=='lmstudio'
  write('storyboard.json',project['storyboard']);write('provider-plan.json',get(base+f'/runs/{row["id"]}/plan'))
  # Wait for the app-owned instance to finish its normal release protocol.
  for attempt in range(20):
   system=get(base+'/system');after=get('http://127.0.0.1:1234/api/v1/models')
   if system['active_provider'] is None and not any(m.get('loaded_instances') for m in after['models']):break
   time.sleep(1)
  assert system['active_provider'] is None;assert not any(m.get('loaded_instances') for m in after['models']);write('models-after.json',after)
  trashed=c.delete(base+f'/projects/{pid}?revision={project["revision"]}').raise_for_status().json();c.delete(base+f'/projects/{pid}/permanent?revision={trashed["revision"]}').raise_for_status()
  write('report.json',dict(actual_provider='lmstudio',qwen_released_before_load=True,completed=True,seconds=round(time.monotonic()-start,3),owned_project_cleaned=pid,model_instances_restored=True));print('Actual Gemma handoff completed; exact owned fixture cleaned',flush=True)
if __name__=='__main__':main()
