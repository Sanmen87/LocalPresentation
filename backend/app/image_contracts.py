"""Versioned passive contracts shared by image providers and editable IR."""
from typing import Literal
from uuid import UUID
from pydantic import BaseModel,ConfigDict,Field,model_validator

QWEN_ID='qwen-image21-turbo'
QWEN_MODEL='qwen-image-2.1-turbo-Q4_K_M.gguf'
QWEN_WORKFLOW='qwen-image21-turbo.gguf.xpu.v1'
SIGMAS=(1.0,.978453,.95418,.926626,.89508,.845148,.704534,.414568,0.0)
MediaKind=Literal['rectangular','full_bleed','supporting','isolated_object','background']
AssetPurpose=Literal['illustration','transparent_cutout','floating_object','hero_object','isolated_concept','foreground_decoration']

class ImageData(BaseModel):
    model_config=ConfigDict(extra='forbid')

class VisualObject(ImageData):
    id:str=Field(pattern=r'^[a-z][a-z0-9_-]{0,31}$')
    name:str=Field(min_length=1,max_length=100)
    evidence:str=Field(min_length=1,max_length=200)
    count:int|None=Field(default=None,ge=1,le=20)
    count_evidence:str=Field(default='',max_length=120)

class VisualRelation(ImageData):
    from_id:str=Field(max_length=32)
    to_id:str=Field(max_length=32)
    description:str=Field(min_length=1,max_length=200)
    evidence:str=Field(min_length=1,max_length=250)

class VisualAssignment(ImageData):
    version:Literal['1.0']='1.0'
    objects:list[VisualObject]=Field(default_factory=list,max_length=8)
    relations:list[VisualRelation]=Field(default_factory=list,max_length=10)
    actions:list[str]=Field(default_factory=list,max_length=6)
    meaning:str=Field(default='',max_length=400)
    medium:Literal['inherit','photograph','editorial_illustration','conceptual_3d','product_render']='inherit'
    lighting:Literal['inherit','soft_studio','natural','dramatic','diffuse']='inherit'
    subject_position:Literal['inherit','left','center','right']='inherit'
    purpose:AssetPurpose='illustration'
    background:Literal['scene','transparent','solid']='scene'
    @model_validator(mode='after')
    def references(self):
        ids=[o.id for o in self.objects]
        if len(set(ids))!=len(ids) or any(r.from_id not in ids or r.to_id not in ids or r.from_id==r.to_id for r in self.relations):raise ValueError('Visual relationships must reference different unique supplied objects')
        return self

class ProviderImageParameters(ImageData):
    """Small common execution envelope; actual sampling controls belong to adapters."""
    provider_id:str=Field(pattern=r'^[a-z][a-z0-9_-]{1,79}$')
    prompt:str=Field(min_length=3,max_length=2000)
    width:int=Field(default=768,ge=256,le=1536)
    height:int=Field(default=768,ge=256,le=1536)
    seed:int|None=Field(default=None,ge=0,le=9007199254740991)
    source_asset_id:UUID|None=None
    variant_count:int=Field(default=1,ge=1,le=4)
    palette_mode:Literal['template','natural']='template'
    prompt_policy:Literal['v1']='v1'
    visual_assignment:VisualAssignment|None=None
    mode:str=Field(default='txt2img',min_length=1,max_length=32)

class QwenImageParameters(ProviderImageParameters):
    provider_id:Literal['qwen-image21-turbo']
    model_id:Literal['qwen-image-2.1-turbo-Q4_K_M.gguf']=QWEN_MODEL
    workflow:Literal['qwen-image21-turbo.gguf.xpu.v1']=QWEN_WORKFLOW
    mode:Literal['txt2img','reference_edit']='txt2img'
    prompt:str=Field(min_length=3,max_length=2000)
    width:int=Field(default=768,ge=256,le=1536,multiple_of=32)
    height:int=Field(default=768,ge=256,le=1536,multiple_of=32)
    seed:int|None=Field(default=None,ge=0,le=9007199254740991)
    source_asset_id:UUID|None=None
    variant_count:int=Field(default=1,ge=1,le=4)
    palette_mode:Literal['template','natural']='template'
    prompt_policy:Literal['v1']='v1'
    visual_assignment:VisualAssignment|None=None
    usage_mode:Literal['research','commercial']='research'
    research_acknowledged:bool=False
    @model_validator(mode='after')
    def limits(self):
        if self.width*self.height>1048576:raise ValueError('Qwen baseline supports at most one megapixel')
        if self.mode=='reference_edit' and not self.source_asset_id:raise ValueError('Reference editing requires a project-owned source image')
        if self.mode=='txt2img' and self.source_asset_id:raise ValueError('A source image requires reference_edit mode')
        return self

class AlphaAnalysis(ImageData):
    version:Literal['1.0']='1.0'
    width:int=Field(gt=0,le=8192)
    height:int=Field(gt=0,le=8192)
    alpha_sha256:str=Field(pattern=r'^[a-f0-9]{64}$')
    minimum:int=Field(ge=0,le=255)
    maximum:int=Field(ge=0,le=255)
    transparent_pixels:int=Field(ge=0)
    partial_pixels:int=Field(ge=0)
    opaque_pixels:int=Field(ge=0)
    visible_bbox:tuple[int,int,int,int]|None=None
    solid_bbox:tuple[int,int,int,int]|None=None
    visible_fraction:float=Field(ge=0,le=1)
    has_transparency:bool

class ImageMedia(ImageData):
    version:Literal['1.0']='1.0'
    kind:MediaKind='rectangular'
    purpose:AssetPurpose='illustration'
    alpha:AlphaAnalysis|None=None
    asset_sha256:str|None=Field(default=None,pattern=r'^[a-f0-9]{64}$')
    overlap_policy:Literal['no_visible_text_overlap','explicit_background']='no_visible_text_overlap'

class ProviderImageGeneration(ImageData):
    """Standard passive trace for future registered local adapters.

    Provider-specific controls are validated by the registered parameter model
    before submission. This bounded snapshot never supplies executable nodes.
    """
    version:Literal['image-provider.v1']='image-provider.v1'
    provider:Literal['comfyui','mock']
    provider_id:str=Field(pattern=r'^[a-z][a-z0-9_-]{1,79}$')
    model_id:str=Field(min_length=1,max_length=255)
    workflow:str=Field(min_length=1,max_length=120)
    job_id:UUID
    prompt:str=Field(min_length=3,max_length=2000)
    effective_prompt:str=Field(min_length=3,max_length=3000)
    prompt_compilation:dict=Field(default_factory=dict)
    parameters:dict=Field(default_factory=dict)
    seed:int=Field(ge=0,le=9007199254740991)
    width:int=Field(ge=256,le=1536)
    height:int=Field(ge=256,le=1536)
    source_asset_id:UUID|None=None
    variant_index:int=Field(default=1,ge=1,le=4)
    variant_count:int=Field(default=1,ge=1,le=4)
    license_status:str=Field(min_length=1,max_length=500)
    palette_profile_sha256:str|None=None
    art_direction_sha256:str|None=None
    alpha:AlphaAnalysis|None=None
    @model_validator(mode='after')
    def bounded_trace(self):
        import json
        if self.provider_id in ('sdxl',QWEN_ID):raise ValueError('Existing providers must use their exact recorded trace contract')
        if len(json.dumps(self.parameters))+len(json.dumps(self.prompt_compilation))>16384:raise ValueError('Provider trace exceeds its bounded passive snapshot budget')
        return self

class QwenImageGeneration(ImageData):
    provider:Literal['comfyui']='comfyui'
    provider_id:Literal['qwen-image21-turbo']='qwen-image21-turbo'
    model_id:Literal['qwen-image-2.1-turbo-Q4_K_M.gguf']=QWEN_MODEL
    workflow:Literal['qwen-image21-turbo.gguf.xpu.v1']=QWEN_WORKFLOW
    job_id:UUID
    mode:Literal['txt2img','reference_edit']
    prompt:str=Field(max_length=2000)
    effective_prompt:str=Field(max_length=3000)
    prompt_compilation:dict=Field(default_factory=dict)
    seed:int
    width:int
    height:int
    steps:Literal[8]=8
    cfg:Literal[1]=1
    sampler:Literal['euler']='euler'
    sigmas:tuple[float,...]=SIGMAS
    vae_device:Literal['cpu']='cpu'
    source_asset_id:UUID|None=None
    source_sha256:str|None=None
    variant_index:int=Field(default=1,ge=1,le=4)
    variant_count:int=Field(default=1,ge=1,le=4)
    usage_mode:Literal['research','commercial']='research'
    license_status:str='Qwen Research License; separate commercial permission required'
    palette_profile_sha256:str|None=None
    art_direction_sha256:str|None=None
    alpha:AlphaAnalysis|None=None
    @model_validator(mode='after')
    def fixed_schedule(self):
        if self.sigmas!=SIGMAS:raise ValueError('The proven Turbo sampling schedule is fixed')
        return self
