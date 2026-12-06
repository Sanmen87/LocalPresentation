"""Owned study-only Comfy plugin: host event intervals, not GPU kernel timings.

Copied into the isolated runtime only by start-study.ps1; never enabled by the
normal SDXL or Qwen launcher. No nodes, external requests or model code added.
"""
import json,os,time,threading
from pathlib import Path
import psutil,torch
from server import PromptServer
import comfy.model_management as mm

NODE_CLASS_MAPPINGS={}
_path=Path(os.environ['LPS_STUDY_EVENTS']);_lock=threading.Lock()
def record(kind,**data):
    value=dict(kind=kind,unix=time.time(),monotonic=time.perf_counter(),**data)
    try:
        mem=psutil.Process().memory_info();value.update(rss_bytes=mem.rss,private_bytes=getattr(mem,'private',None),host_available_bytes=psutil.virtual_memory().available)
        if torch.xpu.is_available():value.update(torch_reserved_bytes=torch.xpu.memory_reserved(),torch_allocated_bytes=torch.xpu.memory_allocated())
        with _lock,_path.open('a',encoding='utf-8') as output:output.write(json.dumps(value)+'\n')
    except Exception:pass # Measurement failure must not change model execution.

_send=PromptServer.instance.send_sync
def send(event,data,*a,**kw):
    if event in ('execution_start','execution_success','execution_error','execution_interrupted','executing','execution_cached'):
        record('event',event=event,node=data.get('node'),prompt_id=data.get('prompt_id'))
    return _send(event,data,*a,**kw)
PromptServer.instance.send_sync=send

def measure(name):
    original=getattr(mm,name)
    def wrapped(*a,**kw):
        token=str(time.perf_counter_ns())
        models=[dict(class_name=type(getattr(m,'model',m)).__name__,load_device=str(getattr(m,'load_device',None)),offload_device=str(getattr(m,'offload_device',None))) for m in a[0]][:8] if name=='load_models_gpu' and a and isinstance(a[0],(list,tuple)) else []
        record(name+'_start',token=token,models=models);start=time.perf_counter()
        try:return original(*a,**kw)
        finally:record(name+'_end',token=token,seconds=time.perf_counter()-start)
    setattr(mm,name,wrapped)
for _name in ('load_models_gpu','unload_all_models','soft_empty_cache'):measure(_name)
record('study_plugin_ready',note='Host wall intervals; asynchronous device work may cross event boundaries; torch residency is not full-device VRAM')
