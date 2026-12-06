"""Hidden, explicitly enabled research adapter on a SEPARATE Comfy server.

Uses normal ImageJobs/GPU leases while the web backend remains running. Never
changes the production Qwen graph/flags or appears as a user-facing provider.
"""
from typing import Literal
from pydantic import Field,model_validator
from app.image_contracts import ProviderImageParameters,ProviderImageGeneration,QWEN_MODEL
from app.image_providers import QwenAdapter,QwenComfyUI
from app.providers.qwen_workflow import graph

ID='qwen-image21-study'
VERSION='qwen-image21.resource-study.v1'

class StudyParameters(ProviderImageParameters):
    provider_id:Literal['qwen-image21-study']
    model_id:Literal['qwen-image-2.1-turbo-Q4_K_M.gguf']=QWEN_MODEL
    workflow:Literal['qwen-image21.resource-study.v1']=VERSION
    mode:Literal['txt2img']='txt2img'
    width:int=Field(default=768,ge=256,le=1536,multiple_of=32)
    height:int=Field(default=768,ge=256,le=1536,multiple_of=32)
    variant_count:Literal[1]=1
    vae_device:Literal['cpu','xpu']='cpu'
    tiled:bool=False
    encoder_device:Literal['default','cpu']='default'
    disable_mmap:bool=False
    usage_mode:Literal['research']='research'
    research_acknowledged:bool=False
    @model_validator(mode='after')
    def bounded(self):
        if self.width*self.height>1048576 or self.source_asset_id:raise ValueError('Study permits bounded txt2img only, without reference resizing')
        return self

class StudyComfyUI(QwenComfyUI):
    provider_id=ID
    async def discover(self,refresh=False):
        value=await super().discover(refresh);value['provider_id']=ID
        value['workflows']=[VERSION] if value.get('workflows') else []
        return value

class StudyAdapter(QwenAdapter):
    id=ID;parameter_model=StudyParameters;internal_only=True
    def descriptor(self):
        value=super().descriptor().model_copy(deep=True)
        value.id=self.id;value.label='Qwen isolated resource study';value.workflow_versions=[VERSION];value.parameters=StudyParameters.model_json_schema()
        value.limitations.append('Internal research only; separate server/device flags required. No web-default or automatic routing.')
        return value
    def authorize(self,p,settings):
        super().authorize(p,settings)
        if not settings.image_study_enabled:raise ValueError('The isolated image resource study is disabled')
    def budget(self,stats,p):
        argv=stats.get('system',{}).get('argv',[])
        if ('--cpu-vae' in argv)!=(p.vae_device=='cpu'):raise ValueError('Study VAE device differs from recorded isolated server flags')
        if ('--disable-mmap' in argv)!=p.disable_mmap:raise ValueError('Study safetensors loader mode differs from the isolated server flags')
        return super().budget(stats,p)
    def build(self,p,prompt,negative,seed,job_id,uploaded):
        if negative or uploaded:raise ValueError('Study has no negative/reference control')
        value=graph(p,prompt,seed,job_id)
        value['2']['inputs']['device']=p.encoder_device
        if p.tiled:
            # Authored builtin node inputs verified on pinned ComfyUI 0.47.0.
            value['9']=dict(class_type='VAEDecodeTiled',inputs=dict(samples=['8',0],vae=['3',0],tile_size=512,overlap=64,temporal_size=64,temporal_overlap=8))
        return value
    def trace(self,p,transport,task_id,seed,index,count,artifacts,prompt,negative,compilation):
        return ProviderImageGeneration(provider=transport.name,provider_id=ID,model_id=QWEN_MODEL,workflow=VERSION,job_id=task_id,prompt=p.prompt,effective_prompt=prompt,prompt_compilation=compilation or {},parameters=p.model_dump(mode='json'),seed=seed,width=p.width,height=p.height,variant_index=index,variant_count=count,license_status='Qwen Research License; non-commercial resource study only')
    def parameters_for_plan(self,*a):raise ValueError('Resource study cannot be selected by a presentation plan')
