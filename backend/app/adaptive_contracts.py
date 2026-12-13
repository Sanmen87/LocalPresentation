"""Portable decisions only. Neither paths nor drawing commands enter this vocabulary."""
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Role = Literal['cover','section','statement','comparison','process','groups','metric','media','closing']
Topology = Literal['poster','margin','band','axis','columns','steps','ledger','satellites','stack','gallery']
Motif = Literal['none','signal','strata','fold','orbit','iris','weave','eclipse','lattice','fan','vault','pulse','gauge']
Treatment = Literal['open','panel','rail','ribbon','index']
Placement = Literal['editorial','edge','layered','transparent','framed','integrated','bleed','collage','scene']
Token = Literal['foreground','accent','heading','muted']
Key = Annotated[str,StringConstraints(pattern=r'^[a-z][a-z0-9-]{1,39}$')]
Phrase = Annotated[str,StringConstraints(strip_whitespace=True,min_length=2,max_length=200,pattern=r'^[^<>\x00-\x1f]+$')]


class Closed(BaseModel):
    model_config = ConfigDict(extra='forbid',frozen=True,allow_inf_nan=False)


class Recipe(Closed):
    role: Role
    layouts: tuple[Topology,...] = Field(min_length=1,max_length=4)
    motifs: tuple[Motif,...] = Field(default=('none',),min_length=1,max_length=4)
    treatments: tuple[Treatment,...] = Field(default=('open',),min_length=1,max_length=3)
    align: Literal['left','center','right'] = 'left'
    placement: Placement = 'editorial'
    share: float = Field(default=.48,ge=.32,le=.59)

    @model_validator(mode='after')
    def usable(self):
        groups = self.role in ('process','comparison','groups')
        allowed = {'columns','steps','ledger','stack','satellites','gallery'} if groups else {'poster','margin','axis','band'}
        if self.role=='process':
            allowed -= {'gallery','satellites'}
        if self.role=='media':
            allowed.discard('axis')
        if set(self.layouts)-allowed or any(len(set(s))!=len(s) for s in (self.layouts,self.motifs,self.treatments)):
            raise ValueError('Incompatible or duplicate recipe options')
        if not groups and self.treatments!=('open',):
            raise ValueError('Treatments require a semantic group')
        if self.role!='media' and self.placement!='editorial':
            raise ValueError('Only media can have an image placement')
        if self.placement!='editorial' and 'band' in self.layouts:
            raise ValueError('Special media placements require margin or poster')
        if 'gauge' in self.motifs and self.role!='metric':
            raise ValueError('Gauge requires an approved percent title')
        if self.role=='metric' and set(self.motifs)-{'none','gauge','fold','vault'}:
            raise ValueError('Avoid unsupported numeric graphics')
        if self.role=='media' and self.placement!='layered' and self.motifs!=('none',):
            raise ValueError('Only layered assets may have a graphic underlay')
        return self


class Art(Closed):
    medium: Phrase
    lighting: Phrase
    texture: Phrase
    angle: Phrase
    environment: Phrase
    avoid: Phrase
    focus: float = Field(default=.55,ge=.3,le=.7)
    scale: float = Field(default=.75,ge=.35,le=.95)
    saturation: Literal['muted','natural','vivid'] = 'natural'
    temperature: Literal['warm','neutral','cool'] = 'neutral'
    frame: Literal['line','matte','offset','inset','corners','stack'] = 'line'


class Professional(Closed):
    version: Literal['professional.v1']
    key: Key
    concept: Phrase
    recipes: tuple[Recipe,...] = Field(min_length=4,max_length=9)
    art: Art
    canvas: Literal['presentation-landscape'] = 'presentation-landscape'
    hero: float = Field(default=1.2,ge=.85,le=1.9)
    metric: float = Field(default=2,ge=1,le=3)
    density: Literal[3,6,9] = 6
    opacity: float = Field(default=.95,ge=.1,le=1)
    stroke: int = Field(default=4,ge=1,le=12)
    repeat_after: int = Field(default=2,ge=1,le=8)
    quiet_after: int = Field(default=2,ge=1,le=4)
    gauge: Literal['ring','bar','strips'] = 'ring'
    diagram: Token = 'accent'
    positive: Token = 'accent'
    warning: Token = 'heading'
    licence: Literal['original-native','CC0-1.0']

    @model_validator(mode='after')
    def coverage(self):
        roles = {r.role for r in self.recipes}
        if len(roles)!=len(self.recipes) or not {'cover','statement','closing','media'}<=roles:
            raise ValueError('Provide unique roles including cover, statement, closing and media')
        return self

    def recipe(self,role):
        rows = {r.role:r for r in self.recipes}
        return rows.get(role,rows['statement'])
