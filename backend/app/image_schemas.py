from uuid import UUID
from pydantic import Field,model_validator,field_validator,SerializeAsAny
from typing import Literal
from app.schemas import Schema,Element,RevisionRequest,Presentation
from app.image_contracts import ImageData,QwenImageParameters,VisualAssignment


class ImageParameters(Schema):
    prompt_policy:Literal['legacy','v1']='legacy'
    visual_assignment:VisualAssignment|None=None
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
    parameters:SerializeAsAny[ImageParameters|QwenImageParameters|ImageData]

    @field_validator('element',mode='plain',json_schema_input_type=Element)
    @classmethod
    def owning_canvas(cls,value,info):
        from app.canvas import CanvasContext
        deck=info.data.get('presentation')
        canvas=CanvasContext.from_presentation(deck) if deck else CanvasContext.resolve()
        return Element.model_validate(value.model_dump(mode='json') if isinstance(value,Element) else value,context={'canvas':canvas})

    @field_validator('parameters',mode='before')
    @classmethod
    def provider_parameters(cls,value):return parse_parameters(value)

    @model_validator(mode='after')
    def image_target(self):
        if self.element.kind!='image':raise ValueError('Выберите блок изображения')
        return self


PARAMETER_MODELS={'sdxl':ImageParameters,'qwen-image21-turbo':QwenImageParameters}

def register_parameters(provider_id,model):
    previous=PARAMETER_MODELS.get(provider_id)
    if previous and previous is not model:raise ValueError('Image provider parameter contract already registered')
    PARAMETER_MODELS[provider_id]=model

def parse_parameters(value):
    if isinstance(value,(ImageParameters,ImageData)):
        provider_id=getattr(value,'provider_id','sdxl')
        if provider_id not in PARAMETER_MODELS or not isinstance(value,PARAMETER_MODELS[provider_id]):raise ValueError('Unregistered provider parameter contract')
        return value
    if not isinstance(value,dict):raise ValueError('Image parameters must be a typed object')
    provider_id=value.get('provider_id','sdxl')
    model=PARAMETER_MODELS.get(provider_id)
    if model is None:raise ValueError('Unsupported image provider')
    return model.model_validate({k:v for k,v in value.items() if not (provider_id=='sdxl' and k=='provider_id')})
