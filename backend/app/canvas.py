"""One versioned page geometry contract; native coordinates are CSS logical px."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

CSS_PX_PER_INCH=96
PT_PER_INCH=72
MM_PER_INCH=25.4
MIN_LOGICAL_SIZE=240
MAX_LOGICAL_SIZE=4096
MAX_RASTER_PIXELS=16_000_000
MAX_EXPORT_BYTES=256*1024*1024
MAX_PAGES=100
GEOMETRY_REVISION='canvas-geometry.v1'


class CanvasData(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False,frozen=True)


class SafeMargins(CanvasData):
    top:float=Field(default=0,ge=0)
    right:float=Field(default=0,ge=0)
    bottom:float=Field(default=0,ge=0)
    left:float=Field(default=0,ge=0)


class PhysicalSize(CanvasData):
    width_mm:float=Field(gt=0)
    height_mm:float=Field(gt=0)


class CanvasSpec(CanvasData):
    version:Literal['1.0']='1.0'
    width:float=Field(gt=0,le=100000)
    height:float=Field(gt=0,le=100000)
    unit:Literal['px','mm','pt']='px'
    preset:Literal['custom','legacy','16:9','4:3','a4','a5','square','9:16']='custom'
    orientation:Literal['portrait','landscape','square']|None=None
    physical_size:PhysicalSize|None=None
    safe_margins:SafeMargins|None=None
    raster_dpi:int=Field(default=144,ge=72,le=300)
    limits:Literal['bounded-v1']='bounded-v1'

    @model_validator(mode='after')
    def consistent(self):
        factor=unit_factor(self.unit);w,h=self.width*factor,self.height*factor
        if not MIN_LOGICAL_SIZE<=min(w,h)<=max(w,h)<=MAX_LOGICAL_SIZE:
            raise ValueError('Canvas logical dimensions must be between 240 and 4096 CSS px')
        if not .25<=w/h<=4:raise ValueError('Canvas aspect ratio must be between 1:4 and 4:1')
        actual='square' if math.isclose(w,h,rel_tol=1e-9) else 'portrait' if h>w else 'landscape'
        if self.orientation and self.orientation!=actual:raise ValueError('Orientation metadata conflicts with authoritative dimensions')
        if self.physical_size:
            if not math.isclose(self.physical_size.width_mm,w*MM_PER_INCH/CSS_PX_PER_INCH,abs_tol=1e-6) or not math.isclose(self.physical_size.height_mm,h*MM_PER_INCH/CSS_PX_PER_INCH,abs_tol=1e-6):
                raise ValueError('Physical metadata conflicts with authoritative dimensions')
        if self.preset in ('a4','a5'):
            dimensions=(210,297) if self.preset=='a4' else (148,210)
            mm=sorted((w*MM_PER_INCH/96,h*MM_PER_INCH/96))
            if any(not math.isclose(a,b,abs_tol=1e-5) for a,b in zip(mm,dimensions)):
                raise ValueError('Paper preset metadata conflicts with dimensions')
        ratios={'legacy':16/9,'16:9':16/9,'4:3':4/3,'square':1,'9:16':9/16}
        if self.preset in ratios and not math.isclose(w/h,ratios[self.preset],rel_tol=1e-6):
            raise ValueError('Aspect preset metadata conflicts with dimensions')
        margins=resolve_margins(self,w,h)
        if w-margins.left-margins.right<96 or h-margins.top-margins.bottom<96:
            raise ValueError('Safe margins must leave at least 96 CSS px in each content dimension')
        raster_dimensions(w,h,self.raster_dpi)
        return self


def unit_factor(unit):
    return {'px':1,'mm':CSS_PX_PER_INCH/MM_PER_INCH,'pt':CSS_PX_PER_INCH/PT_PER_INCH}[unit]


@dataclass(frozen=True)
class LogicalMargins:
    top:float
    right:float
    bottom:float
    left:float


def resolve_margins(spec,w,h):
    if spec.safe_margins:
        factor=unit_factor(spec.unit)
        return LogicalMargins(**{k:v*factor for k,v in spec.safe_margins.model_dump().items()})
    margin=12*unit_factor('mm') if spec.unit!='px' or spec.physical_size or spec.preset in ('a4','a5') else max(16,min(w,h)*.06)
    return LogicalMargins(margin,margin,margin,margin)


def raster_dimensions(width,height,dpi):
    if not isinstance(dpi,int) or not 72<=dpi<=300:raise ValueError('Raster density must be an integer from 72 to 300 DPI')
    w,h=round(width*dpi/96),round(height*dpi/96)
    if w*h>MAX_RASTER_PIXELS or w*h*16>MAX_EXPORT_BYTES:
        raise ValueError('Raster export exceeds pixel area or estimated transient memory budget')
    return w,h


@dataclass(frozen=True)
class CanvasContext:
    width:float
    height:float
    margins:LogicalMargins
    spec:CanvasSpec|None=None
    unit:Literal['px']='px'

    @classmethod
    def resolve(cls,spec=None):
        if spec is None:return cls(1280,720,LogicalMargins(52,64,52,64))
        if not isinstance(spec,CanvasSpec):spec=CanvasSpec.model_validate(spec)
        w,h=spec.width*unit_factor(spec.unit),spec.height*unit_factor(spec.unit)
        return cls(w,h,resolve_margins(spec,w,h),spec)

    @classmethod
    def from_presentation(cls,deck):return cls.resolve(deck.canvas)

    @property
    def legacy(self):return self.spec is None
    @property
    def adapter(self):return 'presentation-ir1.18-canvas' if self.legacy else GEOMETRY_REVISION
    @property
    def aspect_ratio(self):return self.width/self.height
    @property
    def portrait(self):return self.height>self.width
    @property
    def physical(self):return bool(self.spec and (self.spec.unit!='px' or self.spec.physical_size or self.spec.preset in ('a4','a5')))
    @property
    def dpi(self):return self.spec.raster_dpi if self.spec else 96
    @property
    def available(self):return (self.margins.left,self.margins.top,self.width-self.margins.left-self.margins.right,self.height-self.margins.top-self.margins.bottom)
    @property
    def pdf_points(self):return (self.width*72/96,self.height*72/96)
    def raster(self,dpi=None):return raster_dimensions(self.width,self.height,self.dpi if dpi is None else dpi)
    def css(self,value):return format(value,'.12g')+'px'
    def identity(self):
        legacy={'width':self.width,'height':self.height,'unit':'px','adapter':self.adapter}
        if self.legacy:return legacy
        return {**legacy,'spec':self.spec.model_dump(mode='json'),'resolved_margins':self.margins.__dict__,
            'pdf_points':list(self.pdf_points),'raster_dimensions':list(self.raster()),'geometry_revision':GEOMETRY_REVISION}
    @property
    def sha256(self):return hashlib.sha256(json.dumps(self.identity(),ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def validate_element(element,canvas):
    """Owning geometry validation also used for detached explicit-context models."""
    if element.x+element.width>canvas.width+1e-6 or element.y+element.height>canvas.height+1e-6:
        raise ValueError('Element is outside its owning canvas')
    if canvas.legacy and not 16<=element.font_size<=100:raise ValueError('Legacy font size must be from 16 to 100 px')
    if element.kind=='connector' and (element.x!=0 or element.y!=0 or abs(element.width-canvas.width)>1e-6 or abs(element.height-canvas.height)>1e-6):
        raise ValueError('Connector geometry must cover its owning canvas')
    if not canvas.legacy and element.effects and element.effects.rotation:
        radians=math.radians(element.effects.rotation);c,s=abs(math.cos(radians)),abs(math.sin(radians))
        w,h=element.width*c+element.height*s,element.width*s+element.height*c
        x,y=element.x+(element.width-w)/2,element.y+(element.height-h)/2
        if x<0 or y<0 or x+w>canvas.width+1e-6 or y+h>canvas.height+1e-6:
            raise ValueError('Rotated image extends beyond its owning canvas; no destructive resize applied')
