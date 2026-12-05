from uuid import UUID
from pydantic import Field,model_validator
from typing import Literal
from app.schemas import Schema,Element,RevisionRequest,Presentation


class ImageParameters(Schema):
    palette_mode:Literal['template','natural']='template'
    checkpoint:str=Field(min_length=1,max_length=255)
    family:Literal['sd15','sdxl']='sdxl'
    mode:Literal['txt2img','img2img']='txt2img'
    prompt:str=Field(min_length=3,max_length=2000)
    negative_prompt:str=Field(default='text, watermark, logo, low quality',max_length=1500)
    width:int=Field(default=1024,ge=256,le=1536)
    height:int=Field(default=576,ge=256,le=1536)
    steps:int=Field(default=20,ge=1,le=60)
    cfg:float=Field(default=6,ge=1,le=20)
    seed:int|None=Field(default=None,ge=0,le=9007199254740991)
    sampler:Literal['euler','dpmpp_2m']='euler'
    scheduler:Literal['normal','karras']='normal'
    denoise:float=Field(default=.7,ge=.1,le=1)
    profile:Literal['conservative','balanced','quality']='balanced'
    source_asset_id:UUID|None=None
    allow_oom_retry:bool=True
    variant_count:int=Field(default=1,ge=1,le=4)

    @model_validator(mode='after')
    def bounded(self):
        if self.width%64 or self.height%64:raise ValueError('Размеры изображения должны быть кратны 64')
        limit={'conservative':524288,'balanced':1048576,'quality':1572864}[self.profile]
        if self.width*self.height>limit:raise ValueError('Размер превышает бюджет выбранного профиля')
        if self.mode=='img2img' and not self.source_asset_id:raise ValueError('Для image-to-image выберите своё исходное изображение')
        return self


class ImageStart(RevisionRequest):
    presentation:Presentation|None=None
    slide_id:UUID
    element:Element
    parameters:ImageParameters

    @model_validator(mode='after')
    def image_target(self):
        if self.element.kind!='image':raise ValueError('Выберите блок изображения')
        return self
