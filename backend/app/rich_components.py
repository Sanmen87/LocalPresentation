"""Typed, source-bound Rich components; no independent rendering or content model."""
from __future__ import annotations
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field

REGISTRY_VERSION='rich-components.v1'
CanvasKind=Literal['presentation','physical','portrait','landscape','square','custom']


class RichComponent(BaseModel):
    model_config=ConfigDict(extra='forbid',frozen=True)
    id:str
    semantic_purpose:str
    content_slots:tuple[str,...]
    intrinsic_measurement:Literal['shared-chromium-text-and-alpha.v2']='shared-chromium-text-and-alpha.v2'
    geometry_constraints:tuple[str,...]
    eligible_canvas:tuple[CanvasKind,...]
    visual_treatments:tuple[str,...]
    typography_roles:tuple[str,...]
    preservation:tuple[str,...]=('approved_text_and_ids','semantic_groups','connector_endpoints','object_protection','media_crop_focal_effects','font_identity')
    native_compilation:Literal['existing-native-text-shapes-icons-connectors-images.ir1.19']='existing-native-text-shapes-icons-connectors-images.ir1.19'
    child_ids:Literal['stable-source-element-ids']='stable-source-element-ids'
    group_membership:Literal['preserve-authoritative-group-id']='preserve-authoritative-group-id'
    connector_relationships:Literal['preserve-existing-endpoints','none']
    resource_requirements:tuple[str,...]=('existing-fonts',)
    minimum_groups:int=Field(default=0,ge=0)
    maximum_images:int=Field(default=1,ge=0)


CANVAS_KINDS=('presentation','physical','portrait','landscape','square','custom')
_COMPONENTS=(
    RichComponent(id='hero-statement.v1',semantic_purpose='Expressive cover, closing page or dominant statement',
        content_slots=('title','loose_text','footer','optional_image'),geometry_constraints=('physical_safe_area','measured_title_wrap','dominant_single_focal_region'),
        eligible_canvas=CANVAS_KINDS,visual_treatments=('asymmetric_editorial_field','display_scale','organized_whitespace','hero_media'),
        typography_roles=('cover_title','slide_title','body','lead','footer'),connector_relationships='none',resource_requirements=('existing-fonts','optional-existing-image')),
    RichComponent(id='rich-process.v1',semantic_purpose='Ordered native process or timeline with attached connectors',
        content_slots=('title','semantic_groups','shared_text','connectors','footer'),geometry_constraints=('ordered_node_track','group_containment','readable_node_text','connector_clearance'),
        eligible_canvas=CANVAS_KINDS,visual_treatments=('portrait_sequence','landscape_track','measured_node_rhythm'),typography_roles=('slide_title','card_title','body','footer'),
        connector_relationships='preserve-existing-endpoints',minimum_groups=2,maximum_images=0),
    RichComponent(id='rich-comparison.v1',semantic_purpose='Opposing ideas with shared conclusion or context',
        content_slots=('title','two_semantic_groups','shared_text','footer'),geometry_constraints=('balanced_opposition','group_containment','shared_text_separation'),
        eligible_canvas=CANVAS_KINDS,visual_treatments=('split_editorial_grid','measured_column_heights'),typography_roles=('slide_title','card_title','body','footer'),
        connector_relationships='preserve-existing-endpoints',minimum_groups=2,maximum_images=0),
    RichComponent(id='adaptive-bento.v1',semantic_purpose='Adaptive semantic group hierarchy without invented content',
        content_slots=('title','semantic_groups','shared_text','footer'),geometry_constraints=('asymmetric_row_spans','group_containment','bounded_grid_rows'),
        eligible_canvas=CANVAS_KINDS,visual_treatments=('lead_group_span','mixed_width_grid','measured_row_heights'),typography_roles=('slide_title','card_title','body','footer'),
        connector_relationships='preserve-existing-endpoints',minimum_groups=2,maximum_images=0),
    RichComponent(id='image-and-caption.v1',semantic_purpose='Integrated existing image and native explanatory text',
        content_slots=('title','loose_text','image','footer'),geometry_constraints=('side_or_hero_media_slot','alpha_visible_bounds','no_text_media_overlap'),
        eligible_canvas=CANVAS_KINDS,visual_treatments=('side_media','hero_media','aligned_text_column','alpha_aware_balance'),typography_roles=('slide_title','cover_title','body','caption','footer'),
        connector_relationships='none',resource_requirements=('existing-fonts','existing-image-and-alpha')),
)
REGISTRY={component.id:component for component in _COMPONENTS}


def eligible_components(slide,canvas,position=0,total=1):
    groups={e.group_id for e in slide.elements if e.group_id and e.kind in ('text','icon')}
    images=[e for e in slide.elements if e.kind=='image']
    values=[]
    if images and not groups:values.append(REGISTRY['image-and-caption.v1'])
    if slide.semantic_kind=='process' and len(groups)>=2 and not images:values.append(REGISTRY['rich-process.v1'])
    if slide.semantic_kind=='comparison' and len(groups)==2 and not images:values.append(REGISTRY['rich-comparison.v1'])
    if len(groups)>=2 and slide.semantic_kind not in ('process','comparison') and not images:values.append(REGISTRY['adaptive-bento.v1'])
    if not images and not groups and (position in (0,total-1) or slide.semantic_kind in (None,'text')):
        values.append(REGISTRY['hero-statement.v1'])
    return values


def manifest():return [component.model_dump(mode='json') for component in _COMPONENTS]
