"""Resumable real five-slide copy pilot via production API/shared local GPU lease."""
import argparse,json,time,hashlib
from pathlib import Path
from io import BytesIO
from collections import Counter
import httpx
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1]

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--run',action='store_true');ap.add_argument('--url',default='http://127.0.0.1:8080');ap.add_argument('--cleanup',action='store_true');ap.add_argument('--source-project',help='Source project UUID for a new five-slide pilot');args=ap.parse_args()
 if not args.run:raise SystemExit('Pass --run for the authorized local-model pilot')
 out=ROOT/'test-results';statepath=out/'design-tools-pilot-state.json';state=json.loads(statepath.read_text(encoding='utf-8')) if statepath.exists() else {}
 def save():statepath.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
 with httpx.Client(base_url=args.url+'/api',timeout=360,trust_env=False) as c:
  def api(method,path,**kw):
   r=c.request(method,path,**kw);r.raise_for_status();return r.json()
  def models():
   r=httpx.get('http://127.0.0.1:1234/api/v1/models',timeout=10,trust_env=False);r.raise_for_status();return {m['key']:m.get('loaded_instances',[]) for m in r.json()['models']}
  source_id=args.source_project or state.get('source_project')
  if not source_id:raise SystemExit('Pass --source-project UUID for a new five-slide pilot')
  source=api('GET','/projects/'+source_id)
  before=models();state.setdefault('model_instances_before',before)
  if not state.get('project_id'):
   positions=[0,2,8,14,24];outline={'slides':[source['storyboard']['outline']['slides'][i] for i in positions]}
   p=api('POST','/projects',json={'name':'QA · дизайн и инструменты · пять копий','topic':'Проверка оформления на копиях утверждённых слайдов','slide_count':5,'context_tokens':16384,'style':'editorial'})
   state.update(project_id=p['id'],source_project=source['id'],source_revision=source['revision'],positions=[i+1 for i in positions],outline=outline);save()
  pid=state['project_id']
  def current():return api('GET',f'/projects/{pid}')
  p=current();assert p['brief']['name']=='QA · дизайн и инструменты · пять копий'
  if args.cleanup:
   for task in api('GET',f'/projects/{pid}/image-tasks'):
    assert task['status'] not in ('running','queued') and not task.get('remote_unconfirmed'),task
   p=api('DELETE',f'/projects/{pid}?revision={p["revision"]}');api('DELETE',f'/projects/{pid}/permanent?revision={p["revision"]}');state['cleaned']=True;save();print('Owned pilot removed');return
  if not p.get('storyboard'):
   p=api('PUT',f'/projects/{pid}/storyboard',json={'revision':p['revision'],'outline':state['outline']});p=api('POST',f'/projects/{pid}/storyboard/approve',json={'revision':p['revision'],'outline':state['outline']})
  if not state.get('run_id'):
   design={k:source['brief'].get(k) for k in ('style','template_id','template_variant','template_tint','design_prompt','heading_font','body_font','typography_scale')}
   design.update(semantic_design=True,vision_review=True,include_images=True,image_policy='auto',slide_image_policies={1:'required',2:'required',3:'required',5:'off'})
   run=api('POST',f'/projects/{pid}/design',json={'revision':p['revision'],'design':design});state['run_id']=run['id'];save()
  run=next(r for r in api('GET',f'/projects/{pid}/runs') if r['id']==state['run_id'])
  if run['status'] in ('failed','cancelled','interrupted'):api('POST',f'/runs/{run["id"]}/resume')
  deadline=time.monotonic()+1800;last=None
  while time.monotonic()<deadline:
   run=next(r for r in api('GET',f'/projects/{pid}/runs') if r['id']==state['run_id']);marker=(run['status'],run['stage'],run['progress'])
   if marker!=last:print(json.dumps({'status':marker[0],'stage':marker[1],'progress':marker[2]}),flush=True);last=marker
   if run['status'] not in ('queued','running'):break
   time.sleep(2)
  assert run['status']=='completed',run
  p=current();report=api('GET',f'/runs/{run["id"]}/visual');(out/'design-tools-pilot-scenes.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
  assert p['storyboard']['outline']==state['outline']
  assert all(s['illustration'] for s in report['scenes'][:3]) and not report['scenes'][4]['illustration']
  assert any(s['illustration'] and s['kind']!='text' for s in report['scenes'])
  for slide,original in zip(p['presentation']['slides'],state['outline']['slides']):
   text='\n'.join(e['text'] for e in slide['elements'] if e['kind']=='text');assert original['title'] in text and all(b in text for b in original['bullets'])
  if not state.get('tool_checked'):
   original=p['presentation'];slide=original['slides'][4]
   response=api('POST',f'/projects/{pid}/regenerate',json={'revision':p['revision'],'presentation':original,'slide_id':slide['id'],'method':'tools','instruction':'Добавь новый блок с фото рабочего места с ноутбуком и перекомпонуй слайд. Сохрани весь текущий текст, цвета шаблона и читаемость. Сначала выполни нужные инструменты, проверь превью и подготовь предложение.'})
   (out/'design-tools-pilot-proposal.json').write_text(json.dumps(response,ensure_ascii=False,indent=2),encoding='utf-8')
   assert response['provider']=='lmstudio' and not response['mock'];candidate=response['slide']
   assert Counter(e['text'] for e in candidate['elements'] if e['kind']=='text')==Counter(e['text'] for e in slide['elements'] if e['kind']=='text')
   assert any(e['kind']=='image' for e in candidate['elements']) and response['tool_trace'][-1]['tool']=='finish_proposal'
   assert current()['presentation']==original
   value={**original,'slides':[candidate if s['id']==slide['id'] else s for s in original['slides']]}
   p=api('PUT',f'/projects/{pid}/presentation',json={'revision':p['revision'],'presentation':value})
   p=api('PUT',f'/projects/{pid}/presentation',json={'revision':p['revision'],'presentation':original});assert p['presentation']==original
   state['tool_checked']=True;save();print('Real tool proposal/apply/restore passed',flush=True)
  if not state.get('image_task_id'):
   caps=api('GET','/images/status?refresh=true');assert caps['connected'] and not caps['mock'];checkpoint=next(name for name in caps['checkpoints'] if 'sd_xl_base_1.0' in name)
   slide=p['presentation']['slides'][0];image=next(e for e in slide['elements'] if e['kind']=='image')
   task=api('POST',f'/projects/{pid}/image-tasks',json={'revision':p['revision'],'presentation':p['presentation'],'slide_id':slide['id'],'element':image,'parameters':{'checkpoint':checkpoint,'family':'sdxl','prompt':image['image_prompt'],'width':768,'height':448,'steps':16,'seed':22005,'profile':'conservative','variant_count':1,'palette_mode':'template'}})
   state['image_task_id']=task['id'];save()
  deadline=time.monotonic()+1200
  while time.monotonic()<deadline:
   task=next(t for t in api('GET',f'/projects/{pid}/image-tasks') if t['id']==state['image_task_id'])
   if task['status'] not in ('queued','running'):break
   time.sleep(2)
  assert task['status']=='completed',task
  (out/'design-tools-palette-task.json').write_text(json.dumps(task,ensure_ascii=False,indent=2),encoding='utf-8')
  patch=task['result']['patch'];gen=patch['image_generation'];assert gen['palette_profile_sha256'] and 'Presentation art direction' in gen['effective_prompt'] and gen['prompt'] in gen['effective_prompt']
  if not state.get('image_applied'):
   for slide in p['presentation']['slides']:
    for i,e in enumerate(slide['elements']):
     if e['id']==task['result']['element_id']:slide['elements'][i]={**e,**patch}
   p=api('PUT',f'/projects/{pid}/presentation',json={'revision':p['revision'],'presentation':p['presentation']});state['image_applied']=True;save()
  asset=c.get(f'/projects/{pid}/assets/images/{patch["asset_id"]}');asset.raise_for_status();(out/'design-tools-palette-image.jpg').write_bytes(asset.content)
  pdf=c.get(f'/projects/{pid}/export/pdf',timeout=120);pdf.raise_for_status();assert len(PdfReader(BytesIO(pdf.content)).pages)==5;(out/'design-tools-pilot.pdf').write_bytes(pdf.content)
  assert current()['storyboard']['outline']==state['outline']
  after=models();assert before==after,'Loaded model instances changed'
  source_after=api('GET',f'/projects/{source["id"]}');assert source_after==source,'Source presentation changed during the pilot'
  state.update(completed=True,scenes=[{'kind':s['kind'],'illustration':s['illustration']} for s in report['scenes']],palette_effective_prompt=gen['effective_prompt'],model_instances_after=after,source_unchanged=True);save();print(json.dumps({'completed':True,'scenes':state['scenes'],'tool_checked':True,'palette_generated':True,'source_unchanged':True}),flush=True)
if __name__=='__main__':main()
