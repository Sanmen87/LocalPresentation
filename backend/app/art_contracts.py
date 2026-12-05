"""Passive, versioned artistic decisions; never executable model markup."""
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field

ArtStyle=Literal['editorial','corporate','technical','educational','minimal','marketing']
Grammar=Literal['auto','connected_cards','numbered_steps','horizontal_timeline','vertical_timeline','paired_cards','open_columns','emphasized_alternative','open_statement','icon_statement','accent_panel','editorial_quote','highlighted_phrase','plain_groups','numbered_groups','icon_groups','subtle_panels','bento_groups']
IconId=Literal['check','warning','target','document','search','shield','lightbulb','network','clock','chart','quote','step-1','step-2','step-3','step-4','step-5']

class ArtData(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False)

class ArtObservation(ArtData):
    composition:Literal['grid','asymmetric','linear','open']='open'
    cards:Literal['none','subtle','prominent']='subtle'
    borders:Literal['none','hairline','accent']='none'
    whitespace:Literal['compact','balanced','generous']='balanced'
    accents:Literal['type','icon','panel']='type'
    typography:Literal['restrained','editorial','expressive']='restrained'
    imagery:Literal['photograph','illustration','diagram','mixed']='mixed'
    icons:Literal['none','outline']='none'
    decorations:Literal['none','restrained']='restrained'
    process:Literal['connected_cards','numbered_steps','horizontal_timeline','vertical_timeline']|None=None
    comparison:Literal['paired_cards','open_columns']|None=None
    proportions:Literal['balanced','text_dominant','media_dominant']='balanced'

class ArtDirectionProfile(ArtData):
    version:Literal['1.0']='1.0'
    design_profile_sha256:str=Field(pattern=r'^[a-f0-9]{64}$')
    artistic_style:ArtStyle='educational'
    mood:Literal['calm','precise','confident','expressive']='calm'
    composition_preferences:list[Literal['editorial','bento','process','comparison','hero-statement','text-only']]=Field(max_length=6)
    visual_density:Literal['compact','balanced','airy']='balanced'
    whitespace:Literal['compact','balanced','generous']='balanced'
    geometry:Literal['square','rounded','soft']='rounded'
    card_usage:Literal['none','subtle','prominent']='subtle'
    border_usage:Literal['none','hairline','accent']='none'
    decoration_policy:Literal['none','restrained']='restrained'
    iconography_style:Literal['none','outline']='outline'
    process:Literal['connected_cards','numbered_steps','horizontal_timeline','vertical_timeline']='numbered_steps'
    comparison:Literal['paired_cards','open_columns']='open_columns'
    statement:Literal['open_statement','icon_statement','accent_panel','editorial_quote','highlighted_phrase']='open_statement'
    groups:Literal['plain_groups','numbered_groups','icon_groups','subtle_panels','bento_groups']='plain_groups'
    typography_direction:Literal['restrained','editorial','expressive']='restrained'
    imagery_medium:Literal['photograph','illustration','diagram','mixed']='mixed'
    imagery_lighting:Literal['natural','soft','studio']='soft'
    imagery_saturation:Literal['muted','natural','selective']='muted'
    image_composition:Literal['balanced','text_dominant','media_dominant']='balanced'
    image_consistency:Literal['cohesive']='cohesive'
    source_hashes:list[str]=Field(default_factory=list,max_length=32)
    avoid_grammars:list[Grammar]=Field(default_factory=list,max_length=16)

class GrammarSpec(ArtData):
    version:Literal['1.0']='1.0'
    representation:Grammar='auto'
    icons:list[IconId]=Field(default_factory=list,max_length=5)
    icon_purpose:Literal['none','category','stage','warning','quotation','goal']='none'
