"""Experimental future-registry adapter. Intentionally unregistered in production."""
from uuid import uuid4
from pydantic import BaseModel,ConfigDict,Field,model_validator
from workflow import VERSION,MODEL,ENCODER,VAE,build

class ResearchImageRequest(BaseModel):
 model_config=ConfigDict(extra='forbid',strict=True)
 prompt:str=Field(min_length=1,max_length=3000)
 width:int=Field(default=768,ge=256,le=1536,multiple_of=32)
 height:int=Field(default=768,ge=256,le=1536,multiple_of=32)
 seed:int=Field(default=2026120600,ge=0,le=9007199254740991)
 reference_filename:str|None=Field(default=None,pattern=r'^lps-pilot-[a-f0-9]{32}\.png$')
 @model_validator(mode='after')
 def budget(self):
  if self.width*self.height>1048576:raise ValueError('Pilot budget is at most one megapixel')
  return self

class QwenImage21ResearchAdapter:
 """Only compiles a typed request to an authored graph; never owns a GPU worker."""
 provider_id='qwen-image21-turbo-gguf-xpu.research.v1'
 workflow_version=VERSION
 production_enabled=False
 model_files=(MODEL,ENCODER,VAE)
 license_id='Qwen-Research; separate commercial license required'
 capabilities=dict(text_to_image=True,reference_image=True,native_rgba=True,batch_size=1,max_pixels=1048576,steps=8,cfg=1,sampler='euler',device='xpu',requires_explicit_download=True,user_visual_acceptance_pending=True)
 def compile(self,request:ResearchImageRequest):
  if not isinstance(request,ResearchImageRequest):raise TypeError('Validated research request required')
  return build(request.prompt,request.width,request.height,request.seed,'pilot/'+uuid4().hex,request.reference_filename)
