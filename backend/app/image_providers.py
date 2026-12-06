"""Provider registry and adapters; execution belongs solely to existing ImageJobs."""
import time
from pydantic import Field
from app.image_contracts import ImageData,QwenImageParameters,QwenImageGeneration,QWEN_ID,QWEN_MODEL,QWEN_WORKFLOW
from app.image_schemas import ImageParameters
from app.providers.comfyui import ComfyUI,ComfyError
from app.providers.qwen_workflow import REQUIRED,ENCODER,VAE,graph as qwen_graph

class ImageProviderDescriptor(ImageData):
    version:str='1.0'
    id:str
    label:str
    experimental:bool=False
    model_ids:list[str]
    workflow_versions:list[str]
    formats:list[str]
    text_to_image:bool
    image_to_image:bool
    reference_editing:bool
    native_alpha:bool
    negative_prompt:bool
    resolutions:dict
    parameters:dict
    resources:dict
    license:dict
    limitations:list[str]=Field(default_factory=list)

class QwenComfyUI(ComfyUI):
    output_node='10';request_timeout=30;provider_id=QWEN_ID
    release_reserved_limit=4*1024**2;release_live_limit=1024**2
    async def discover(self,refresh=False):
        try:
            stats=await self.stats()
            if refresh or self.cached is None or time.monotonic()-self.cached_at>60:
                objects=await self.json('GET','/object_info')
                def files(node,key):return objects.get(node,{}).get('input',{}).get('required',{}).get(key,[[]])[0]
                missing=[n for n in REQUIRED if n not in objects]
                installed=QWEN_MODEL in files('UnetLoaderGGUF','unet_name') and ENCODER in files('CLIPLoader','clip_name') and VAE in files('VAELoader','vae_name')
                self.cached=dict(checkpoints=[QWEN_MODEL] if installed else [],missing_nodes=missing);self.cached_at=time.monotonic()
            version=str(stats.get('system',{}).get('comfyui_version','0.0.0'));protocol=tuple(int(x) for x in version.split('.')[:3])>=(0,47,0)
            return dict(provider='comfyui',provider_id=QWEN_ID,mock=False,connected=True,**self.cached,gpu=self.resources.gpu,version=version,
                workflows=[QWEN_WORKFLOW] if protocol and self.cached['checkpoints'] and not self.cached['missing_nodes'] else [],
                error=None if protocol and self.cached['checkpoints'] and not self.cached['missing_nodes'] else 'Install the three explicitly selected Qwen files and compatible GGUF nodes; no automatic download')
        except Exception as error:
            return dict(provider='comfyui',provider_id=QWEN_ID,mock=False,connected=False,checkpoints=[],missing_nodes=[],workflows=[],gpu=self.resources.gpu,
                error='Experimental Qwen server unavailable. Start scripts/qwen-image21/start.ps1; SDXL remains available.')

class SDXLAdapter:
    id='sdxl'
    parameter_model=ImageParameters
    def descriptor(self):
        return ImageProviderDescriptor(id=self.id,label='SDXL / SD 1.5',model_ids=[],workflow_versions=['txt2img.v1','img2img.v1'],formats=['image/jpeg','image/png'],
            text_to_image=True,image_to_image=True,reference_editing=False,native_alpha=False,negative_prompt=True,
            resolutions=dict(multiple_of=64,min=256,max=1536),parameters=ImageParameters.model_json_schema(),resources=dict(estimated=True,hardware_profile=True),
            license=dict(status='checkpoint_specific',description='Selected checkpoint license applies; installed official SDXL base uses CreativeML Open RAIL++-M'),limitations=['No native alpha; img2img uses denoise strength, not native reference editing'])
    def model_id(self,p):return p.checkpoint
    def parameters_for_plan(self,settings,r,assignment):
        return ImageParameters(checkpoint=settings.checkpoint,prompt=r.positive_prompt,width=r.width,height=r.height,prompt_policy='v1',visual_assignment=assignment,
            steps=settings.steps,profile=settings.profile,negative_prompt=r.negative_prompt,variant_count=settings.variants if settings.mode=='assisted' else 1)
    def workflow(self,p):return p.mode+'.v1'
    def sampling_facts(self,p):return dict(steps=p.steps,cfg=p.cfg,sampler=p.sampler,scheduler=p.scheduler)
    def authorize(self,p,settings):
        if p.visual_assignment and (p.visual_assignment.background=='transparent' or p.visual_assignment.purpose!='illustration'):raise ValueError('SDXL cannot generate native transparent assets. Select an authorized native-alpha provider.')
    def build(self,p,prompt,negative,seed,job_id,uploaded):
        from app.image_workflows import graph
        return graph(p.model_copy(update=dict(prompt=prompt,negative_prompt=negative)),seed,job_id,uploaded)
    def budget(self,stats,p):
        from app.image_workflows import budget
        return budget(stats,p)
    def trace(self,p,transport,task_id,seed,index,count,artifacts,prompt,negative,compilation):
        from app.schemas import ImageGeneration
        return ImageGeneration(provider=transport.name,job_id=task_id,workflow=self.workflow(p),checkpoint=p.checkpoint,family=p.family,prompt=p.prompt,negative_prompt=p.negative_prompt,
            seed=seed,width=p.width,height=p.height,steps=p.steps,cfg=p.cfg,sampler=p.sampler,scheduler=p.scheduler,denoise=1 if p.mode=='txt2img' else p.denoise,
            profile=p.profile,source_asset_id=p.source_asset_id,source_sha256=artifacts.get('source_sha256'),variant_index=index,variant_count=count,
            prompt_compilation=compilation)

class QwenAdapter:
    id=QWEN_ID
    parameter_model=QwenImageParameters
    def descriptor(self):
        return ImageProviderDescriptor(id=self.id,label='Qwen-Image-2.1-Turbo',experimental=True,model_ids=[QWEN_MODEL],workflow_versions=[QWEN_WORKFLOW],formats=['image/png'],
            text_to_image=True,image_to_image=False,reference_editing=True,native_alpha=True,negative_prompt=False,
            resolutions=dict(multiple_of=32,min=256,max=1536,max_pixels=1048576,tested=[[768,768],[1024,1024],[768,1024],[1024,768]]),
            parameters=QwenImageParameters.model_json_schema(),resources=dict(estimated=True,min_available_host_ram_bytes=8*1024**3,estimated_gpu_bytes=12*1024**3,vae_device='cpu'),
            license=dict(id='qwen-research',commercial_permission_required=True,url='https://huggingface.co/Qwen/Qwen-Image-2.1-Turbo/blob/fc13ba1986fcb905854dc8de2f52eee395f49b5b/LICENSE',description='Non-commercial research/evaluation; separate commercial license required'),
            limitations=['Experimental CPU-VAE baseline is slower than warm SDXL','Host-memory retention needs further study','Native alpha may have soft shadow/edge artifacts','No denoise-strength or negative-prompt control; fixed eight-step Turbo schedule'])
    def model_id(self,p):return p.model_id
    def parameters_for_plan(self,settings,r,assignment):
        return QwenImageParameters(provider_id=self.id,prompt=r.positive_prompt,width=r.width,height=r.height,visual_assignment=assignment,
            variant_count=settings.variants if settings.mode=='assisted' else 1,usage_mode=settings.usage_mode,research_acknowledged=settings.research_acknowledged)
    def workflow(self,p):return p.workflow
    def sampling_facts(self,p):return dict(steps=8,cfg=1,sampler='euler',schedule='official-turbo-fixed')
    def authorize(self,p,settings):
        if not settings.experimental_images:raise ValueError('Experimental image providers are disabled')
        if not p.research_acknowledged:raise ValueError('Explicit acknowledgement of the experimental Qwen Research License is required')
        if p.usage_mode=='commercial' and not settings.qwen_commercial_licensed:raise ValueError('Qwen commercial use requires separately configured license authorization')
    def build(self,p,prompt,negative,seed,job_id,uploaded):
        if negative:raise ValueError('Qwen Turbo CFG1 does not support negative prompting')
        return qwen_graph(p,prompt,seed,job_id,uploaded)
    def budget(self,stats,p):
        devices=[d for d in stats.get('devices',[]) if d.get('type')=='xpu']
        if not devices:raise ValueError('The proven Qwen baseline requires Intel XPU; CPU/CUDA fallback is not automatic')
        d=devices[0];required=12*1024**3;allocated=max(0,d.get('torch_vram_total',0)-d.get('torch_vram_free',0));available=d.get('vram_free',0)+allocated
        ram=stats.get('system',{}).get('ram_free',0)
        minimum_ram=(8 if allocated<1024**3 else 2)*1024**3
        if available<required or ram<minimum_ram:raise ValueError('Insufficient measured host/GPU headroom for the experimental Qwen baseline')
        return dict(estimated_bytes=required,available_bytes=available,host_available_bytes=ram,device=d.get('name'),estimate=True,note='Admission estimate; PyTorch reservation is not full device memory usage')
    def trace(self,p,transport,task_id,seed,index,count,artifacts,prompt,negative,compilation):
        return QwenImageGeneration(job_id=task_id,mode=p.mode,prompt=p.prompt,effective_prompt=prompt,prompt_compilation=compilation or {},seed=seed,width=p.width,height=p.height,
            source_asset_id=p.source_asset_id,source_sha256=artifacts.get('source_sha256'),variant_index=index,variant_count=count,usage_mode=p.usage_mode)

class ImageProviderRegistry:
    def __init__(self,settings,resources):
        self.settings=settings;self.adapters={};self.transports={}
        self.qwen=QwenComfyUI(settings.model_copy(update=dict(comfyui_url=settings.qwen_comfyui_url,comfyui_owner_token=settings.qwen_owner_token)),resources)
        self.register(SDXLAdapter());self.register(QwenAdapter(),self.qwen)
        if settings.image_study_enabled:
            from app.image_study import StudyAdapter,StudyComfyUI
            remote=StudyComfyUI(settings.model_copy(update=dict(comfyui_url=settings.image_study_url,comfyui_owner_token=settings.image_study_owner_token)),resources)
            self.register(StudyAdapter(),remote)
    def register(self,adapter,transport=None):
        if adapter.id in self.adapters:raise ValueError('Duplicate image provider ID')
        from app.image_contracts import ProviderImageParameters
        if not set(ProviderImageParameters.model_fields)<=set(adapter.parameter_model.model_fields)|({'provider_id'} if adapter.id=='sdxl' else set()):raise ValueError('Provider parameters must implement the common passive execution envelope')
        from app.image_schemas import register_parameters
        register_parameters(adapter.id,adapter.parameter_model)
        self.adapters[adapter.id]=adapter;self.transports[adapter.id]=transport
    def adapter(self,p):
        value=self.adapters.get(getattr(p,'provider_id','sdxl'))
        if value is None:raise ValueError('Selected image provider is not registered in this application instance')
        return value
    def transport(self,p,default):return self.transports[self.adapter(p).id] or default
    def contract(self,p,transport):
        a=self.adapter(p);return dict(version='1.0',provider_id=a.id,model_id=a.model_id(p),workflow=a.workflow(p),endpoint=transport.url if hasattr(transport,'url') else 'mock')
    def validate(self,p,transport,frozen=None):
        self.adapter(p).authorize(p,self.settings)
        if frozen and frozen!=self.contract(p,transport):raise ValueError('Restore the recorded image provider/model/workflow endpoint before resume')
    async def catalog(self,default,refresh=False):
        result=[]
        for a in self.adapters.values():
            if getattr(a,'internal_only',False):continue
            descriptor=a.descriptor();remote=self.transports[a.id] or default
            enabled=not descriptor.experimental or self.settings.experimental_images
            if not enabled:status=dict(connected=False,error='Experimental provider is disabled',checkpoints=[],workflows=[])
            elif remote.name=='mock':status=dict(connected=True,mock=True,checkpoints=['MOCK.safetensors'],workflows=descriptor.workflow_versions)
            else:status=await remote.discover(refresh)
            data=descriptor.model_dump(mode='json')
            if not data['model_ids']:data['model_ids']=status.get('checkpoints',[])
            result.append(dict(**data,status=status,enabled=enabled,commercial_authorized=self.settings.qwen_commercial_licensed if a.id==QWEN_ID else None))
        selected=self.settings.image_default_provider
        if selected!= 'sdxl' and not self.settings.experimental_images:selected='sdxl'
        return dict(version='1.0',default=selected,providers=result)
