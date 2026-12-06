"""Local role decisions and content-sized native containers; content stays verbatim."""
from __future__ import annotations
import math,re
from app.typography_contracts import TextStyle,TextSpan
from app.composition_layouts import arrange,box


def assign_roles(slide,spec,policy):
    s=slide.model_copy(deep=True);texts=[e for e in s.elements if e.kind=='text'];bodies=[e for e in texts if e.role=='body']
    heading=next((e for e in texts if e.role=='title'),texts[0]);emphasis=spec.visual_emphasis
    quote=getattr(spec,'emphasis_quote','')
    matches=[e for e in texts if quote and quote in e.text]
    metric=next((e for e in bodies if re.fullmatch(r'[+−\-]?\d[\d\s.,]*(?:[%₽€$]|тыс\.|млн)?',e.text.strip())),None)
    question=next((e for e in texts if '?' in e.text),None)
    focus=matches[0] if len(matches)==1 else metric if emphasis=='metric' or metric and emphasis in ('balanced','content') else question if emphasis=='question' else heading if emphasis=='title' or spec.layout_family=='cover' else next((e for e in bodies if e.weight>=600),bodies[0] if bodies else heading) if emphasis in ('content','key_statement','warning','quote','call_to_action') or s.semantic_kind=='callout' else heading
    if len(matches)>1:
        source_matches=[e for e in matches if e.role=='title' or e.weight==400]
        if len(source_matches)==1:focus=source_matches[0]
    if emphasis=='question' and focus is None:focus=heading
    if s.semantic_kind in ('cards','comparison','process') and not quote and emphasis in ('balanced','content','key_statement','warning','quote','call_to_action'):focus=heading
    if emphasis in ('media','diagram'):focus=None
    if focus and len(focus.text)>240 and not quote:focus=heading
    for e in texts:
        if e.text_style:continue
        role='footer' if e.role=='footer' else 'eyebrow' if e.role=='eyebrow' else 'slide_title' if e.role=='title' else 'card_title' if e.group_id and e.weight>=600 else 'body_large' if len(e.text)<90 else 'body'
        if e==heading and spec.layout_family=='cover':role='cover_title'
        elif e==heading and focus and focus!=heading:role='section_title'
        if e==focus:
            if metric is e:role='metric'
            elif emphasis=='question':role='display' if len(e.text)<70 else 'hero_statement'
            elif emphasis=='quote':role='quote'
            elif emphasis=='call_to_action' or spec.layout_family=='closing':role='call_to_action'
            elif e.group_id and len(e.text)>75:role='lead'
            elif e.role!='title' and len(e.text)<165:role='hero_statement'
        elif e.role=='body' and not e.group_id and focus is heading:role='lead' if len(e.text)<130 else 'body'
        e.text_style=TextStyle(role=role,dominant=e==focus)
        if quote and e==focus and quote in e.text and len(quote)<len(e.text):
            start=e.text.index(quote);e.text_style.spans=[TextSpan(start=start,end=start+len(quote),text=quote)]
    return s


def preferred_size(e,policy):
    r=policy.roles[e.text_style.role];size=r.preferred;length=len(e.text)
    if e.text_style.role in ('cover_title','display','hero_statement','call_to_action','quote'):
        size-=max(0,length-30)*.28
    if e.text_style.role=='slide_title':size+=8 if length<26 else -max(0,length-70)*.1
    if e.text_style.role=='body_large' and length>65:size-=3
    return max(r.minimum,min(r.maximum,round(size)))


def prepare(slide,spec,profile,policy):
    s=arrange(slide,spec,profile);s=assign_roles(s,spec,policy)
    gap={'tight':16,'normal':24,'relaxed':32}[spec.spacing]
    images=[e for e in s.elements if e.kind=='image'];header=next(e for e in s.elements if e.kind=='text' and e.role=='title')
    family=spec.layout_family;full=family in ('full-bleed-left','full-bleed-right')
    left=family in ('media-left','full-bleed-left') or family not in ('media-right','full-bleed-right','asymmetric-split') and spec.media_placement=='left'
    bottom=family=='media-bottom' or images and spec.media_placement=='bottom'
    x,w=64,1152
    if images and not bottom:
        mw=508 if full else 392 if family=='asymmetric-split' else 432
        x=mw+64 if full and left else 64+mw+gap if left else 64
        w=1280-mw-gap-128 if full else 1152-mw-gap
    editorial=family=='editorial' and not images
    if editorial:box(header,(64,88,352,520));x,w=472,744
    else:box(header,(x,88 if family in ('cover','closing','hero-statement') else 52,w,260))
    content_y=204;content_end=446 if bottom else 640
    groups={}
    for e in s.elements:
        if e.group_id:groups.setdefault(e.group_id,[]).append(e)
        if e.kind=='text':
            r=policy.roles[e.text_style.role];e.font_size=preferred_size(e,policy);e.line_height=r.line_height;e.text_align=spec.alignment
            for span in e.text_style.spans:span.color=profile.colors.accent
    loose=[e for e in s.elements if e.kind=='text' and e.role=='body' and not e.group_id]
    process=s.semantic_kind=='process' and groups
    columns=len(groups) if process else len(groups) if len(groups)<=3 and w>1000 else 2 if len(groups)>1 else 1
    if spec.grouping=='rows' and not process:columns=1
    rows=math.ceil(len(groups)/max(1,columns));shared=112 if loose and groups and not process else 0
    gh=(content_end-content_y-shared-gap*(max(1,rows)-1))/max(1,rows);gw=(w-gap*(columns-1))/max(1,columns)
    group_plans=[]
    for i,(gid,members) in enumerate(groups.items()):
        gx=x+(i%columns)*(gw+gap);gy=content_y+(i//columns)*(gh+gap)
        if process:gx=64+i*(1152-gap*(columns-1))/columns+i*gap;gw=(1152-gap*(columns-1))/columns;gh=122
        pad=16 if gw<400 else 24
        for e in members:
            if e.kind=='text':box(e,(gx+pad,gy+pad,gw-2*pad,max(1,gh-2*pad)))
            if e.kind=='shape' and e.shape_purpose in ('semantic_container','background_panel'):
                e.container_style='plain' if family in ('cover','closing','hero-statement','editorial') else 'panel'
        group_plans.append(dict(id=gid,x=gx,y=gy,width=gw,height=gh,padding=pad))
    for e in loose:box(e,(x,content_y,w,max(1,content_end-content_y)))
    return s,dict(x=x,width=w,top=content_y,end=content_end,gap=gap,groups=group_plans,process=bool(process),editorial=editorial,bottom=bool(bottom),family=family)


def adapt(slide,plan,probes,policy):
    """Use actual font-size probes. Widths remain those measured by Chromium."""
    s=slide.model_copy(deep=True);by={str(e.id):e for e in s.elements};gap=plan['gap']
    def pick(e,cap):
        variants=probes[str(e.id)]['variants'];valid=[v for v in variants if v['height']+2<=cap]
        v=max(valid,key=lambda v:v['size']) if valid else min(variants,key=lambda v:v['size'])
        e.font_size=v['size'];e.height=math.ceil(v['height'])+2;return v
    header=next(e for e in s.elements if e.kind=='text' and e.role=='title')
    pick(header,360 if plan['editorial'] else 260);top=plan['top'] if plan['editorial'] else max(plan['top'],header.y+header.height+40)
    if plan['family'] in ('cover','closing','hero-statement') and header.text_style.dominant:top=max(top,300)
    end=plan['end'];available=max(1,end-top)
    loose=[e for e in s.elements if e.kind=='text' and e.role=='body' and not e.group_id]
    shared=min(112,available*.3) if loose and plan['groups'] and not plan['process'] else 0
    groups=plan['groups'];row_count=len({g['y'] for g in groups}) or 1
    row_keys=sorted({g['y'] for g in groups})
    row_budgets={}
    if plan.get('measured_rows'):
        # A timeline row with a label AND an explanation cannot share the same
        # budget as a label-only row. Reserve actual minimum measured heights,
        # including the common explanation, before distributing spare space.
        minimum=lambda e:min(v['height'] for v in probes[str(e.id)]['variants'])+2
        floors={key:0 for key in row_keys}
        for g in groups:
            texts=[e for e in s.elements if e.kind=='text' and e.group_id==g['id']]
            need=sum(minimum(e) for e in texts)+2*g['padding']+10*max(0,len(texts)-1)
            floors[g['y']]=max(floors[g['y']],g.get('minimum_height',0),need)
        if loose:
            loose_min=sum(minimum(e) for e in loose)+gap*(len(loose)-1)
            shared=min(max(shared,loose_min),max(loose_min,available-sum(floors.values())-gap*len(row_keys)))
        remaining=available-shared-(gap if shared else 0)-gap*max(0,len(row_keys)-1)
        spare=max(0,remaining-sum(floors.values()))/max(1,len(row_keys))
        row_budgets={key:height+spare for key,height in floors.items()}
    group_area=available-shared-(gap if shared else 0);row_h=(group_area-gap*(row_count-1))/row_count
    measured_groups=[]
    for g in groups:
        members=[e for e in s.elements if e.group_id==g['id']];texts=[e for e in members if e.kind=='text'];pad=g['padding']
        width=probes.get('group_widths',{}).get(g['id'],g['width']);gx=g['x']+(g['width']-width)/2
        cap=plan.get('process_cap',122) if plan['process'] else row_budgets.get(g['y'],row_h)
        if plan['process'] and plan.get('director_bound_process'):cap=min(cap,available)
        # Reserve a natural label at its preferred size, then fit remaining text.
        remaining=cap-2*pad-10*max(0,len(texts)-1);heights=[]
        for i,e in enumerate(texts):
            e.width=width-2*pad-g.get('leading',0)
            reserve=sum(min(v['height'] for v in probes[str(other.id)]['variants'])+2 for other in texts[i+1:])
            v=pick(e,max(1,remaining-reserve));remaining-=e.height;heights.append(e.height)
        height=max(g.get('minimum_height',0),sum(heights)+2*pad+10*max(0,len(texts)-1))
        measured_groups.append((g,members,texts,gx,width,height,pad))
    equal_height=max((r[5] for r in measured_groups),default=0) if plan['process'] or s.semantic_kind=='comparison' or policy.container_mode=='balanced' else None
    for g,members,texts,gx,width,height,pad in measured_groups:
        height=equal_height or height;row=row_keys.index(g['y'])
        offset=sum(row_budgets[key]+gap for key in row_keys[:row]) if row_budgets else row*(row_h+gap)
        gy=top if plan['process'] else top+offset+max(0,row_budgets.get(g['y'],row_h)-height)/2
        if plan['process']:height=max(88,height)
        for e in members:
            if e.kind=='shape':box(e,(gx,gy,width,height) if e.shape_purpose in ('semantic_container','diagram_node','background_panel') else (gx,gy,4,height))
        total_text=sum(e.height for e in texts)+10*max(0,len(texts)-1)
        ty=gy+max(pad,(height-total_text)/2) if plan['process'] or policy.container_mode=='balanced' else gy+pad
        for e in texts:box(e,(gx+pad+g.get('leading',0),ty,width-2*pad-g.get('leading',0),e.height));ty+=e.height+10
    if plan['process']:
        band_bottom=max((e.y+e.height for e in s.elements if e.shape_purpose=='diagram_node'),default=top+122)
        loose_top=band_bottom+32;loose_end=end
        for e in s.elements:
            if e.kind=='image' and not plan['bottom']:e.y=loose_top;e.height=max(1,end-loose_top)
    else:loose_top=end-shared if shared else top;loose_end=end
    if loose:
        cap=max(1,(loose_end-loose_top-gap*(len(loose)-1))/len(loose));total=0
        for e in loose:pick(e,cap);total+=e.height
        total+=gap*(len(loose)-1)
        y=loose_top+max(0,(loose_end-loose_top-total)/2) if any(e.text_style.dominant for e in loose) or plan['family'] in ('cover','closing','hero-statement') else loose_top
        for e in loose:box(e,(plan['x'],y,plan['width'],e.height));y+=e.height+gap
    for e in s.elements:
        if e.kind=='shape' and not e.group_id and e.width<=100 and e.height<=8:box(e,(header.x,header.y+header.height+18,e.width,4))
        if e.kind=='image' and not plan['process'] and not plan['bottom'] and plan['family'] not in ('full-bleed-left','full-bleed-right'):
            old_bottom=e.y+e.height;e.y=max(e.y,top);e.height=max(1,old_bottom-e.y)
            if e.effects and e.effects.frame=='circle':
                size=min(e.width,e.height);e.width=e.height=size
    # A too-dense candidate may temporarily exceed the canvas. The candidate
    # engine rejects it individually; it must not abort other authored layouts.
    return s
