"""Stop only the verified owned, idle isolated research runtime; never SDXL."""
import json,time
from datetime import datetime
from pathlib import Path
import httpx,psutil
ROOT=Path(__file__).resolve().parents[2];RUNTIME=ROOT/'.cache/qwen-image21-pilot/runtime'
def main():
 state=json.loads((RUNTIME/'server.json').read_text(encoding='utf-8-sig'));proc=psutil.Process(state['pid'])
 assert str(RUNTIME).lower() in proc.exe().lower()
 assert abs(proc.create_time()-datetime.fromisoformat(state['created']).timestamp())<2,'PID was recycled; do not terminate'
 with httpx.Client(base_url='http://127.0.0.1:8189',timeout=15,trust_env=False) as c:
  queue=c.get('/queue').raise_for_status().json();assert not queue.get('queue_running') and not queue.get('queue_pending'),'Do not stop active work'
  before=c.get('/system_stats').raise_for_status().json()
 members=[*reversed(proc.children(recursive=True)),proc];owned=[dict(pid=p.pid,created=p.create_time()) for p in members]
 for member in members:
  try:
   member.terminate();member.wait(timeout=10)
  except psutil.NoSuchProcess:pass
 assert all(not psutil.pid_exists(p['pid']) or abs(psutil.Process(p['pid']).create_time()-p['created'])>2 for p in owned)
 out=ROOT/'test-results/qwen-image21-xpu';out.mkdir(parents=True,exist_ok=True)
 (out/'owned-runtime-stop.json').write_text(json.dumps(dict(processes=owned,stopped=True,stopped_unix=time.time(),gpu_before=before,available_ram_after=psutil.virtual_memory().available,sdxl_untouched=True),indent=2),encoding='utf-8');print('Verified idle Qwen runtime stopped; SDXL service left unchanged')
if __name__=='__main__':main()
