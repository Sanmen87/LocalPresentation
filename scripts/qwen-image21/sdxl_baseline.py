"""Ten fixed SDXL controls via the existing app worker/GPU lease, never user decks."""
import json,sys,time
from pathlib import Path
from uuid import uuid4
import httpx,psutil
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'backend'))
from app.schemas import Presentation,Slide,Element,Theme

def main():
 out=ROOT/'test-results/qwen-image21-xpu/sdxl';out.mkdir(parents=True,exist_ok=True)
 cases=json.loads(Path(__file__).with_name('prompts.json').read_text(encoding='utf-8'));statepath=out/'state.json'
 with httpx.Client(base_url='http://127.0.0.1:8080/api',timeout=90,trust_env=False) as c:
  def api(method,path,**kwargs):return c.request(method,path,**kwargs).raise_for_status().json()
  def save():statepath.write_text(json.dumps(state,indent=2),encoding='utf-8')
  if statepath.exists():state=json.loads(statepath.read_text())
  else:
   assert not api('GET','/system')['active_provider']
   image=Element(kind='image',x=0,y=0,width=720,height=720,image_prompt=cases[0]['prompt'])
   existing=[v for v in api('GET','/projects') if v['brief']['name']=='QA Qwen SDXL semantic controls'];assert len(existing)<=1
   p=api('GET','/projects/'+existing[0]['id']) if existing else api('POST','/projects',json=dict(name='QA Qwen SDXL semantic controls',topic='Isolated image provider comparison',slide_count=1));pid=p['id'];assert p['presentation'] is None
   deck=Presentation(project_id=pid,title='Research image controls',theme=Theme(),slides=[Slide(title='Research fixture',layout='custom',elements=[image])])
   p=api('PUT',f'/projects/{pid}/presentation',json=dict(revision=p['revision'],presentation=deck.model_dump(mode='json')))
   state=dict(project_id=pid,name=p['brief']['name'],jobs={});save()
  p=api('GET','/projects/'+state['project_id']);assert p['brief']['name']==state['name']=='QA Qwen SDXL semantic controls';pid=p['id'];slide=p['presentation']['slides'][0];element=slide['elements'][0]
  for index,case in enumerate(cases):
   caseout=out/case['id'];caseout.mkdir(exist_ok=True)
   if (caseout/'report.json').exists():continue
   if case['id'] not in state['jobs']:
    params=dict(checkpoint='sd_xl_base_1.0.safetensors',family='sdxl',palette_mode='natural',prompt=case['prompt'],negative_prompt='',width=768,height=768,steps=30,cfg=6.0,seed=2026120600+index,sampler='euler',scheduler='normal',denoise=1,profile='balanced',allow_oom_retry=False,variant_count=1)
    row=api('POST',f'/projects/{pid}/image-tasks',json=dict(revision=p['revision'],slide_id=slide['id'],element=element,parameters=params));state['jobs'][case['id']]=row['id'];save()
   taskid=state['jobs'][case['id']];start=time.monotonic();samples=[]
   while time.monotonic()-start<1800:
    row=next(v for v in api('GET',f'/projects/{pid}/image-tasks') if v['id']==taskid);samples.append(dict(seconds=round(time.monotonic()-start,3),available_ram=psutil.virtual_memory().available))
    if row['status'] not in ['queued','running']:break
    time.sleep(2)
   (caseout/'job.json').write_text(json.dumps(row,ensure_ascii=False,indent=2),encoding='utf-8')
   if row['status']!='completed':raise RuntimeError(row)
   actual=row['result']['patch']['image_generation'];assert actual.get('effective_prompt',actual['prompt'])==case['prompt'];assert actual['width']==768 and actual['height']==768
   asset=row['result']['asset'];r=c.get(f'/projects/{pid}/assets/images/{asset["id"]}').raise_for_status();extension='.png' if asset['media_type']=='image/png' else '.jpg';(caseout/('image'+extension)).write_bytes(r.content)
   report=dict(case=case,parameters=actual,job_id=taskid,observed_wait_seconds=round(time.monotonic()-start,3),samples=samples,wall_time_note='Use persisted task/history timestamps for resumed jobs; API wait alone excludes prior process time.')
   (caseout/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(case['id']+' completed',flush=True)
  p=api('GET','/projects/'+pid);assert p['brief']['name']==state['name'];trashed=api('DELETE',f'/projects/{pid}?revision={p["revision"]}');api('DELETE',f'/projects/{pid}/permanent?revision={trashed["revision"]}');state['cleaned']=True;save();print('Ten controls completed; exact owned fixture cleaned',flush=True)

if __name__=='__main__':main()
