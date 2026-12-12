"""Passive typography data. Offsets count Unicode code points, never markup."""
from typing import Literal,get_args
from pydantic import BaseModel,ConfigDict,Field,model_validator

TypographyRole=Literal['display','hero_statement','cover_title','slide_title','section_title','card_title','lead','body_large','body','supporting_text','caption','eyebrow','quote','metric','call_to_action','footer']
TypographyProfile=Literal['corporate','editorial','educational','technological','minimal','marketing']


class TypographyData(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False)


class TextSpan(TypographyData):
    start:int=Field(ge=0,le=600)
    end:int=Field(ge=1,le=600)
    text:str=Field(min_length=1,max_length=160)
    weight:Literal[400,600,700]|None=None
    color:str|None=Field(default=None,pattern=r'^#[a-fA-F0-9]{6}$')


class TextStyle(TypographyData):
    version:Literal['2.0']='2.0'
    role:TypographyRole='body'
    dominant:bool=False
    spans:list[TextSpan]=Field(default_factory=list,max_length=8)


class RolePolicy(TypographyData):
    minimum:int=Field(ge=8,le=200)
    preferred:int=Field(ge=8,le=200)
    maximum:int=Field(ge=8,le=200)
    weights:list[Literal[400,600,700]]=Field(min_length=1,max_length=3)
    preferred_weight:Literal[400,600,700]=400
    line_height:float=Field(ge=1,le=1.6)
    minimum_line_height:float=Field(default=1,ge=.8,le=1.6)
    maximum_line_height:float=Field(default=1.6,ge=1,le=2)
    alignments:list[Literal['left','center','right']]=Field(min_length=1,max_length=3)

    @model_validator(mode='after')
    def ordered(self):
        if not self.minimum<=self.preferred<=self.maximum:raise ValueError('Role sizes must be ordered')
        if self.preferred_weight not in self.weights:raise ValueError('Preferred weight must be allowed')
        if not self.minimum_line_height<=self.line_height<=self.maximum_line_height:raise ValueError('Role line-height range must contain the preferred value')
        return self


class TypographyPolicy(TypographyData):
    version:Literal['2.0','page-typography.v1']='2.0'
    profile:TypographyProfile='educational'
    roles:dict[TypographyRole,RolePolicy]
    container_mode:Literal['content','balanced']='content'
    max_candidates:Literal[6]=6
    max_font_probes:Literal[6]=6
    max_measurement_rounds:Literal[2]=2

    @model_validator(mode='after')
    def complete(self):
        if set(self.roles)!=set(get_args(TypographyRole)):raise ValueError('A typography policy must define every supported role')
        if self.version=='2.0' and any(r.minimum<16 or r.maximum>100 for r in self.roles.values()):raise ValueError('Legacy typography bounds remain 16..100 px')
        return self
