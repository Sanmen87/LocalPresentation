"""Authored media/native refinements inside the existing measurement budget."""
import json,math
from app.composition_layouts import box

def prepare(slide,plan,intent,deck):
    images=[e for e in slide.elements if e.kind=='image']
    hero=intent.resource.kind=='hero_image' or intent.narrative_role in ('cover','section_opener')
    if images and hero and len(images)==1 and plan['family'] in ('full-bleed-left','full-bleed-right'):
        left=plan['family']=='full-bleed-left';mw=608;x=mw+40 if left else 64;w=568
        plan.update(x=x,width=w,media_hero=True)
        for e in slide.elements:
            if e.kind=='text' and e.role not in ('footer','eyebrow'):e.x=x;e.width=w
        box(images[0],(0 if left else 672,0,mw,720))
        # Groups are never erased to accommodate media; full-bleed hero is
        # meant for statements. Other semantic candidates remain available.
        if len(plan['groups'])>1:raise ValueError('Hero full bleed cannot squeeze multiple semantic groups; choose supporting layout')
        for g in plan['groups']:
            g.update(x=x,width=w)
            for e in slide.elements:
                if e.kind=='text' and e.group_id==g['id']:e.width=w-2*g['padding']
    icons=[e for e in slide.elements if e.kind=='icon']
    loose=[e for e in slide.elements if e.kind=='text' and e.role=='body' and not e.group_id]
    if not images and not plan['groups'] and len(icons)==1 and loose and plan['width']>=700:
        plan['standalone_icon']=dict(id=str(icons[0].id),x=plan['x'],size=112)
        plan['x']+=152;plan['width']-=152
        for e in loose:e.x=plan['x'];e.width=plan['width']
    elif not images and intent.resource.kind=='semantic_icons' and len(plan['groups'])==1 and len(icons)==1 and slide.semantic_kind in ('text','callout'):
        g=plan['groups'][0]
        if g['width']>=700:
            g.update(leading=136,minimum_height=112+2*g['padding'])
            plan['group_standalone_icon']=dict(id=str(icons[0].id),group=g['id'],padding=g['padding'],size=112)
            for e in slide.elements:
                if e.kind=='text' and e.group_id==g['id']:e.width=g['width']-2*g['padding']-g['leading']
    # Process numbers/icons are standalone stage cues, with room reserved on
    # BOTH axes by the same measured group padding. No decorative filler.
    if slide.semantic_kind=='process' and not images:
        plan['native_process_emphasis']=True
        for g in plan['groups']:
            if any(e.kind=='icon' and e.group_id==g['id'] for e in slide.elements):
                g['padding']=max(52,g['padding'])
                for e in slide.elements:
                    if e.kind=='text' and e.group_id==g['id']:e.width=max(1,g['width']-2*g['padding'])
    return slide,plan

def adapt(slide,plan):
    if plan.get('group_standalone_icon'):
        v=plan['group_standalone_icon'];icon=next(e for e in slide.elements if str(e.id)==v['id'])
        panel=next(e for e in slide.elements if e.group_id==v['group'] and e.shape_purpose in ('semantic_container','diagram_node'))
        box(icon,(panel.x+v['padding'],panel.y+(panel.height-v['size'])/2,v['size'],v['size']))
    if plan.get('standalone_icon'):
        v=plan['standalone_icon'];icon=next(e for e in slide.elements if str(e.id)==v['id'])
        body=next(e for e in slide.elements if e.kind=='text' and e.role=='body' and not e.group_id)
        box(icon,(v['x'],min(plan['end']-v['size'],body.y),v['size'],v['size']))
    if plan.get('native_process_emphasis'):
        for e in slide.elements:
            if e.kind!='icon':continue
            panel=next((p for p in slide.elements if p.group_id==e.group_id and p.shape_purpose=='diagram_node'),None)
            if panel:box(e,(panel.x+10,panel.y+10,36,36))
    # Actual source proportions and contain preserve pixels; images are not
    # stretched and no model-inferred focal point can override a manual one.
    return slide

def rank(slide,gate,intent):
    images=[e for e in slide.elements if e.kind=='image'];native=[e for e in slide.elements if e.kind=='icon']
    alpha=gate.get('alpha_geometry',{})
    area=sum(alpha[str(e.id)]['visible_pixels'] if str(e.id) in alpha else e.width*e.height for e in images)/(1280*720)
    hero=intent.resource.kind=='hero_image' or intent.narrative_role in ('cover','section_opener')
    media_score=min(100,area/.45*100) if images and hero else 100
    native_score=min(100,max((e.width for e in native),default=100)/80*100) if not images and slide.semantic_kind in ('text','callout') else 100
    # Eight percent can distinguish equally readable heroes, never bypass a
    # hard gate or overwhelm readable group structure. Record every component.
    weight=.20 if images and hero else .08
    old=gate['score'];gate['score']=round((1-weight)*old+weight*(media_score if images else native_score),3)
    gate['visual_assets']=dict(previous_score=old,media_area_fraction=round(area,4),hero=hero,media_scale_score=media_score,native_scale_score=native_score,weight=weight,
        alpha_aware=bool(alpha),frame_area_fraction=round(sum(e.width*e.height for e in images)/(1280*720),4),
        interpretation='heuristic over measured native geometry; semantic/pixel quality requires visual review')
