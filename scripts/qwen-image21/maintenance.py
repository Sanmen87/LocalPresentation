"""Exclusive research window: stop only idle app backend, restore exact container."""
import argparse,hashlib,json,subprocess,time
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[2];MARKER=ROOT/'.cache/qwen-image21-pilot/maintenance.json'
def docker(*args):return subprocess.check_output(['docker',*args],cwd=ROOT,text=True).strip()
def digest(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def main():
 parser=argparse.ArgumentParser();parser.add_argument('action',choices=['enter','leave']);args=parser.parse_args()
 with httpx.Client(base_url='http://127.0.0.1:8080/api',timeout=30,trust_env=False) as c:
  def get(path):return c.get(path).raise_for_status().json()
  if args.action=='enter':
   if MARKER.exists() and not json.loads(MARKER.read_text()).get('restored'):raise RuntimeError('Existing maintenance window; inspect before reuse')
   assert get('/system')['active_provider'] is None
   models=httpx.get('http://127.0.0.1:1234/api/v1/models',trust_env=False).raise_for_status().json()['models'];assert not any(m.get('loaded_instances') for m in models)
   projects=get('/projects');before={p['id']:digest(get('/projects/'+p['id'])) for p in projects};templates=digest(get('/templates'))
   for p in projects:
    assert not any(r['status'] in ['queued','running','awaiting_selection'] for r in get(f'/projects/{p["id"]}/runs'))
    assert not any(r['status'] in ['queued','running'] or r.get('remote_unconfirmed') for r in get(f'/projects/{p["id"]}/image-tasks'))
   cid=docker('compose','ps','-q','backend');assert cid and '\n' not in cid
   assert docker('inspect','--format','{{index .Config.Labels "com.docker.compose.service"}}',cid)=='backend'
   assert docker('inspect','--format','{{.State.Running}}',cid)=='true'
   docker('stop','--time','30',cid);assert docker('inspect','--format','{{.State.Running}}',cid)=='false'
   value=dict(container_id=cid,backend_stopped=True,restored=False,projects=before,templates=templates,entered_unix=time.time());MARKER.write_text(json.dumps(value,indent=2));print('Idle owned backend stopped; no second scheduler/production inference can compete')
  else:
   value=json.loads(MARKER.read_text());assert value['backend_stopped'] and not value['restored'];cid=value['container_id']
   assert docker('inspect','--format','{{index .Config.Labels "com.docker.compose.service"}}',cid)=='backend'
   # Restore only the recorded existing container, with its original image/config.
   docker('start',cid)
   for attempt in range(60):
    try:get('/health');break
    except httpx.HTTPError:time.sleep(1)
   else:raise RuntimeError('Backend health not restored')
   current={p['id']:digest(get('/projects/'+p['id'])) for p in get('/projects')};assert current==value['projects'],'User data changed; do not roll back'
   assert digest(get('/templates'))==value['templates'],'Templates changed; do not roll back'
   value.update(restored=True,backend_stopped=False,restored_unix=time.time());MARKER.write_text(json.dumps(value,indent=2));print('Exact backend container restored; project/template fingerprints unchanged')
if __name__=='__main__':main()
