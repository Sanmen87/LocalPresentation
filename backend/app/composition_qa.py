"""Deterministic measured ranking, with hard content/structure/readability gates."""
from __future__ import annotations
from collections import Counter
import math
from app.design_system import check_design


def overlap(a,b):
    return max(0,min(a.x+a.width,b.x+b.width)-max(a.x,b.x))*max(0,min(a.y+a.height,b.y+b.height)-max(a.y,b.y))


def assess(deck,original,candidate,profile,measurements,preferred,typography_policy=None,image_loader=None):
    critical=[];warnings=[];old={e.id:e for e in original.elements};new={e.id:e for e in candidate.elements}
    if old.keys()!=new.keys():critical.append('element_identity_changed')
    if Counter(e.text for e in original.elements if e.kind=='text')!=Counter(e.text for e in candidate.elements if e.kind=='text'):critical.append('text_changed')
    for key,e in old.items():
        c=new.get(key)
        if c is None:continue
        if (e.kind,e.group_id,e.shape_purpose,e.connector_from,e.connector_to)!=(c.kind,c.group_id,c.shape_purpose,c.connector_from,c.connector_to):critical.append('semantic_structure_changed')
        if e.kind=='image' and (e.asset_id,e.image_prompt,e.image_generation,e.effects,e.image_media)!=(c.asset_id,c.image_prompt,c.image_generation,c.effects,c.image_media):critical.append('media_changed')
        if e.kind=='text' and (e.font_asset_id,e.font_family)!=(c.font_asset_id,c.font_family):critical.append('font_changed')
    for row in measurements:
        if row['kind']=='connector':continue
        if row['x']<-.5 or row['y']<-.5 or row['x']+row['width']>1280.5 or row['y']+row['height']>720.5:critical.append('out_of_bounds:'+row['id'])
        if row['kind']=='text' or row['caption']:
            if row['scroll_height']>row['client_height']+1 or row['scroll_width']>row['client_width']+1:critical.append('text_overflow:'+row['id'])
    texts=[e for e in candidate.elements if e.kind=='text'];media=[e for e in candidate.elements if e.kind=='image']
    from app.alpha_geometry import masks_for,overlap as alpha_overlap
    masks=masks_for(candidate,image_loader)
    collision=lambda a,b:alpha_overlap(a,b,masks)
    for e in texts:
        floor=16 if e.role in ('footer','eyebrow') else 32 if e.role=='title' else 22
        if typography_policy and e.text_style:floor=typography_policy.roles[e.text_style.role].minimum
        if e.font_size<floor:critical.append('small_text:'+str(e.id))
    for i,a in enumerate(texts+media):
        for b in (texts+media)[i+1:]:
            if collision(a,b)>4:
                image=a if a.kind=='image' else b if b.kind=='image' else None
                other=b if image is a else a
                allowed=image and image.image_media and image.image_media.overlap_policy=='explicit_background' and image.z_index<other.z_index
                if allowed:warnings.append('explicit_image_background_requires_visual_contrast_review')
                else:critical.append('content_overlap:'+str(a.id)+':'+str(b.id))
    for e in texts:
        if not e.group_id:continue
        panels=[p for p in candidate.elements if p.group_id==e.group_id and p.shape_purpose in ('semantic_container','diagram_node')]
        if panels and not any(e.x>=p.x and e.y>=p.y and e.x+e.width<=p.x+p.width+.01 and e.y+e.height<=p.y+p.height+.01 for p in panels):critical.append('group_escaped:'+str(e.id))
        if any(p.z_index>=e.z_index and overlap(p,e)>4 for p in panels):critical.append('container_hides_text:'+str(e.id))
    containers=[e for e in candidate.elements if e.shape_purpose in ('semantic_container','diagram_node')]
    for i,panel in enumerate(containers):
        for other in containers[i+1:]:
            if panel.group_id!=other.group_id and overlap(panel,other)>4:critical.append('group_overlap')
        for e in texts+media:
            if e.group_id!=panel.group_id and collision(panel,e)>4:
                allowed=e.kind=='image' and e.image_media and e.image_media.overlap_policy=='explicit_background' and e.z_index<panel.z_index
                if not allowed:critical.append('group_collision:'+str(e.id))
    # Unclassified/decoration shapes are preserved, and may not accidentally hide text.
    for p in candidate.elements:
        if candidate.composition.version=='2.2' and p.container_style=='plain':continue
        if p.kind!='shape' or p.shape_purpose in ('semantic_container','diagram_node','background_panel'):continue
        for e in texts:
            if overlap(p,e)>4:critical.append('decoration_overlap:'+str(p.id))
    if candidate.composition.version=='2.2':
        icons=[e for e in candidate.elements if e.kind=='icon']
        for i,a in enumerate(icons):
            for b in texts+media+icons[i+1:]:
                if collision(a,b)>4:
                    allowed=b.kind=='image' and b.image_media and b.image_media.overlap_policy=='explicit_background' and b.z_index<a.z_index
                    if not allowed:critical.append('icon_collision:'+str(a.id)+':'+str(b.id))
    checks=check_design(deck.model_copy(update={'slides':[candidate]}),profile,image_loader)
    if checks['solid_color_issues']:critical.append('contrast')
    if candidate.background_style or deck.theme.background_style:warnings.append('gradient_contrast_requires_visual_review')
    sizes=[e.font_size for e in texts if e.role=='body']
    text_size=sum(sizes)/max(1,len(sizes))
    # Approximate text footprint, separately from allocated boxes. Penalizes overly
    # empty and overly dense canvases, without rewarding overlapping containers.
    ink=sum(min(e.width*e.height,len(e.text)*e.font_size**2*.52) for e in texts)
    occupied=(ink+sum(masks[str(e.id)].histogram()[255] if str(e.id) in masks else e.width*e.height for e in media))/(1280*720)
    utilization=max(0,1-abs(occupied-.42)/.42)
    ratio_errors=[]
    for e in media:
        if e.width<160 or e.height<120:critical.append('tiny_media:'+str(e.id))
        if str(e.id) in masks:
            bounds=masks[str(e.id)].getbbox()
            if not bounds or bounds[2]-bounds[0]<80 or bounds[3]-bounds[1]<64:critical.append('tiny_visible_subject:'+str(e.id))
        actual=e.width/e.height
        target={'16:9':16/9,'4:3':4/3,'1:1':1,'3:4':3/4}.get(candidate.composition.media_aspect_ratio,4/3)
        if e.effects and e.effects.frame=='circle':target=1
        elif e.image_generation:target=e.image_generation.width/e.image_generation.height
        ratio_errors.append(abs(math.log(actual/target)))
    image_quality=max(0,1-sum(ratio_errors)/max(1,len(ratio_errors)))
    preference=1 if candidate.composition.layout_family==preferred.layout_family else 0
    semantic=1 if (candidate.semantic_kind=='process' and candidate.composition.layout_family=='process' or candidate.semantic_kind=='comparison' and candidate.composition.layout_family=='comparison' or candidate.semantic_kind=='cards' and candidate.composition.layout_family=='bento') else 0
    emphasis=candidate.composition.visual_emphasis
    emphasis_score=min(1,sum(e.width*e.height for e in media)/(1280*720)/.35) if emphasis=='media' else min(1,max((e.font_size for e in texts if e.role=='title'),default=32)/64) if emphasis=='title' else utilization
    components=dict(readability=min(1,text_size/32),space_use=utilization,image_proportion=image_quality,preferred=preference,semantic=semantic,emphasis=emphasis_score)
    score=round(35*components['readability']+25*utilization+15*image_quality+5*preference+10*semantic+10*emphasis_score,3)
    return dict(valid=not critical,score=score,critical=sorted(set(critical)),warnings=warnings,components=components,
                minimum_body_font=min(sizes,default=0),occupancy=round(occupied,4),design_checks=checks,
                alpha_geometry={key:dict(visible_pixels=m.histogram()[255],visible_bbox=m.getbbox(),method='actual scaled pixels, alpha>8, one-pixel conservative dilation') for key,m in masks.items()})
