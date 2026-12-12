"""Experimental declarative layout data; no executable model-generated markup."""
from __future__ import annotations
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,model_validator

PLAN_VERSION='generative-layout-plan.v1'


class PlanData(BaseModel):
    model_config=ConfigDict(extra='forbid',frozen=True,allow_inf_nan=False)


class RelativeFrame(PlanData):
    x:float=Field(ge=0,le=1)
    y:float=Field(ge=0,le=1)
    width:float=Field(gt=0,le=1)
    height:float=Field(gt=0,le=1)
    @model_validator(mode='after')
    def bounded(self):
        if self.x+self.width>1.000001 or self.y+self.height>1.000001:raise ValueError('Relative frame exceeds its declared space')
        return self


class LayoutNode(PlanData):
    id:str=Field(pattern=r'^[a-z][a-z0-9-]{0,47}$')
    binding:Literal['title','loose','group','image','footer','decoration']
    ref:str|None=Field(default=None,max_length=64)
    frame:RelativeFrame
    space:Literal['safe','canvas']='safe'
    anchor:Literal['top_left','center','bottom_left']='top_left'
    priority:int=Field(default=3,ge=1,le=5)
    layer:int|None=Field(default=None,ge=0,le=20)
    treatment:Literal['plain','panel','surface','accent']='plain'
    flow:Literal['stack','center']='stack'
    padding:float=Field(default=16,ge=0,le=80)
    gap:float=Field(default=12,ge=0,le=60)

    @model_validator(mode='after')
    def binding_layer_default(self):
        if self.layer is None:object.__setattr__(self,'layer',0 if self.binding=='decoration' else 5)
        return self


class VisualGroup(PlanData):
    id:str=Field(pattern=r'^[a-z][a-z0-9-]{0,47}$')
    parent:str|None=None
    children:tuple[str,...]=Field(min_length=1,max_length=30)
    purpose:Literal['semantic','visual','layer']


class SpatialRelation(PlanData):
    kind:Literal['left_of','above','aligned_left','aligned_bottom','contains']
    source:str
    target:str


class GenerativeLayoutPlan(PlanData):
    version:Literal['generative-layout-plan.v1']=PLAN_VERSION
    id:str=Field(pattern=r'^[a-z][a-z0-9-]{0,47}$')
    intent:str=Field(min_length=3,max_length=300)
    eligible_canvas:tuple[Literal['presentation','physical','portrait','landscape','square'],...]=Field(min_length=1,max_length=5)
    asymmetry:float=Field(default=0,ge=0,le=1)
    component_ids:tuple[str,...]=Field(default=(),max_length=8)
    nodes:tuple[LayoutNode,...]=Field(min_length=1,max_length=30)
    visual_groups:tuple[VisualGroup,...]=Field(default=(),max_length=12)
    relations:tuple[SpatialRelation,...]=Field(default=(),max_length=40)

    @model_validator(mode='after')
    def coherent_graph(self):
        ids=[n.id for n in self.nodes]
        if len(ids)!=len(set(ids)):raise ValueError('Layout node IDs must be unique')
        known=set(ids);groups={g.id:g for g in self.visual_groups}
        if len(groups)!=len(self.visual_groups):raise ValueError('Visual group IDs must be unique')
        for group in self.visual_groups:
            if group.parent==group.id or group.parent and group.parent not in groups:raise ValueError('Invalid visual-group parent')
            if any(child not in known and child not in groups for child in group.children):raise ValueError('Visual-group child does not exist')
        for relation in self.relations:
            if relation.source not in known or relation.target not in known or relation.source==relation.target:raise ValueError('Spatial relation references unknown nodes')
        def depth(group):
            seen=set();value=0
            while group and group.parent:
                if group.id in seen:raise ValueError('Visual-group cycle')
                seen.add(group.id);value+=1;group=groups.get(group.parent)
            return value
        if any(depth(g)>3 for g in self.visual_groups):raise ValueError('Visual-group nesting is bounded to three levels')
        return self
