"""Execution extension of Director VisualResource; all values are passive data."""
from typing import Literal
from uuid import UUID
from pydantic import Field,model_validator
from app.art_contracts import ArtData
from app.director_contracts import VisualResource

Category=Literal['hero_illustration','supporting_illustration','realistic_photograph','conceptual_illustration','semantic_icon','native_diagram','numeric_metric','chart','decorative_vector','typography_only','none']
MediaRole=Literal['hero','full_bleed','supporting','background','cutout','conceptual_visual','decorative']

class AssetSettings(ArtData):
    engine:Literal['legacy','v1']='legacy'
    mode:Literal['manual','automatic','assisted']='manual'
    checkpoint:str=Field(default='',max_length=255)
    variants:int=Field(default=2,ge=2,le=4)
    steps:int=Field(default=16,ge=1,le=60)
    profile:Literal['conservative','balanced','quality']='conservative'
    @model_validator(mode='after')
    def selected_model(self):
        if self.engine=='v1' and self.mode!='manual' and not self.checkpoint.strip():raise ValueError('Select an installed diffusion checkpoint explicitly')
        return self

class AssetResource(VisualResource):
    """Existing planning fields plus frozen execution/requirements/provenance."""
    version:Literal['1.1']='1.1'
    resource_id:str=Field(min_length=1,max_length=80)
    slide_position:int=Field(ge=1,le=100)
    slide_id:UUID
    element_id:UUID|None=None
    category:Category
    media_role:MediaRole='supporting'
    required:bool=False
    provider:Literal['native','existing','comfyui','mock']='native'
    subject:str=Field(default='',max_length=2000)
    composition_guidance:str=Field(default='',max_length=500)
    art_direction_reference:str=Field(default='',max_length=64)
    positive_prompt:str=Field(default='',max_length=2000)
    negative_prompt:str=Field(default='text, letters, labels, watermark, logo, low quality, distorted anatomy',max_length=1500)
    source_hash:str=Field(pattern='^[a-f0-9]{64}$')
    status:Literal['planned','generating','awaiting_selection','ready','omitted','failed','interrupted','cancelled','manual']='planned'
    job_id:UUID|None=None
    generation_attempt:int=Field(default=0,ge=0,le=5)
    selected_variant:int|None=Field(default=None,ge=1,le=4)
    width:int=Field(default=768,ge=256,le=1536)
    height:int=Field(default=448,ge=256,le=1536)
    slot_width:float=Field(default=0,ge=0,le=1280)
    slot_height:float=Field(default=0,ge=0,le=720)
    provenance:dict=Field(default_factory=dict)
    reason:str=Field(default='',max_length=1500)

class AssetPlan(ArtData):
    version:Literal['1.0']='1.0'
    source_hash:str=Field(pattern='^[a-f0-9]{64}$')
    imagery_style:dict
    resources:list[AssetResource]=Field(max_length=400)

class AssetChoice(ArtData):
    revision:int=Field(ge=1)
    expected_job_id:UUID
    resource_id:str=Field(min_length=1,max_length=80)
    variant:int|None=Field(default=None,ge=1,le=4)

class AssetRetry(ArtData):
    revision:int=Field(ge=1)
    expected_job_id:UUID
