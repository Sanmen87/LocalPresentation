"""Authored native geometry. Never removes blocks, text, containers or links."""
from __future__ import annotations
import math
from app.schemas import Slide


def inside(e, box):
    return box.x <= e.x+e.width/2 <= box.x+box.width and box.y <= e.y+e.height/2 <= box.y+box.height


def annotate(slide,scene):
    """One-time classification of geometry authored by Visual v3, on a private copy."""
    s=slide.model_copy(deep=True);s.semantic_kind=scene['kind']
    nodes={e.connector_from for e in s.elements if e.kind=='connector'}|{e.connector_to for e in s.elements if e.kind=='connector'}
    panels=[e for e in s.elements if e.kind=='shape' and (e.id in nodes or e.width>100 and e.height>100)]
    for i,panel in enumerate(panels):
        panel.group_id=f'g{i}';panel.shape_purpose='diagram_node' if panel.id in nodes else 'semantic_container'
        for e in s.elements:
            if e.id==panel.id or e.kind in ('image','connector') or e.role in ('title','footer','eyebrow'):continue
            if inside(e,panel):
                e.group_id=panel.group_id
                if e.kind=='shape':e.shape_purpose='decoration'
    for e in s.elements:
        if e.kind=='shape' and not e.shape_purpose:e.shape_purpose='decoration'
    return s


def estimate(e,width,size=None):
    """Only a starting allocation; Chromium measures and rejects overflow later."""
    size=size or e.font_size
    return sum(max(1,math.ceil(len(line)*size*.54/max(1,width))) for line in e.text.split('\n'))*size*(e.line_height or 1.22)


def box(e,rect):
    e.x,e.y,e.width,e.height=[round(v,3) for v in rect]


def flow(items,rect,gap,align):
    if not items:return
    x,y,w,h=rect
    needs=[estimate(e,w) for e in items]
    available=h-gap*(len(items)-1)
    # Allocate extra room proportionally, retaining all content even when it cannot fit.
    total=sum(needs)
    heights=[n*available/max(total,1) for n in needs]
    if len(items)>1 and items[0].weight>=600 and total<=available:
        heights=[needs[0]+2,*[n*(available-needs[0]-2)/max(1,sum(needs[1:])) for n in needs[1:]]]
    for e,height in zip(items,heights):
        box(e,(x,y,w,max(1,height)));e.text_align=align;y+=height+gap


def image_boxes(images,rect,gap,ratio):
    if not images:return
    x,y,w,h=rect;cols=1 if len(images)==1 else 2;rows=math.ceil(len(images)/cols)
    cw,ch=(w-gap*(cols-1))/cols,(h-gap*(rows-1))/rows
    for i,e in enumerate(images):
        r=1 if e.effects and e.effects.frame=='circle' else {'16:9':16/9,'4:3':4/3,'1:1':1,'3:4':3/4}.get(ratio)
        ew,eh=cw,ch
        if r:
            ew=min(cw,ch*r);eh=ew/r
        box(e,(x+(i%cols)*(cw+gap)+(cw-ew)/2,y+(i//cols)*(ch+gap)+(ch-eh)/2,ew,eh))


def arrange(slide,spec,profile):
    s=slide.model_copy(deep=True);s.composition=spec;s.layout='custom'
    gap={'tight':16,'normal':24,'relaxed':36}[spec.spacing]
    density={'airy':1.08,'regular':1,'compact':.90}[spec.content_density]
    variant={'display':1.12,'editorial':1,'compact':.94}[spec.typography_variant]
    images=[e for e in s.elements if e.kind=='image']
    if len(images)>4:raise ValueError('Composition v2 supports at most four existing images')
    family=spec.layout_family
    if images and family=='text-only':raise ValueError('Text-only cannot remove existing images')
    placement=spec.media_placement
    if images and placement=='none':raise ValueError('A media composition must place every image')
    if not images and family in ('media-left','media-right','media-bottom','full-bleed-left','full-bleed-right','asymmetric-split'):
        raise ValueError('This layout requires an existing image block')
    if family in ('media-left','full-bleed-left'):placement='left'
    if family in ('media-right','full-bleed-right','asymmetric-split'):placement='right'
    if family=='media-bottom':placement='bottom'
    content=(64,216,1152,424);media=None;title=(64,52,1152,124)
    if images:
        if placement=='bottom':
            content=(64,200,1152,242);media=(64,466,1152,176)
        elif placement in ('left','right','background'):
            left=placement=='left';mw=392 if family=='asymmetric-split' else 432
            full=family in ('full-bleed-left','full-bleed-right')
            if full:mw=508;media=(0 if left else 1280-mw,0,mw,720)
            else:media=(64 if left else 1216-mw,216,mw,424)
            cx=media[0]+mw+gap if left else 64;cw=1152-mw-gap
            if full:cw=1280-mw-gap-128;cx=mw+64 if left else 64;title=(cx,52,cw,124)
            content=(cx,216,cw,424)
        else:raise ValueError('Image placement is required')
    if family in ('cover','closing','hero-statement'):
        title=(content[0],120 if family!='closing' else 160,content[2],176)
        content=(content[0],384 if family=='closing' else 336,content[2],208 if family=='closing' else 256)
    elif family=='editorial' and not images:
        title=(64,64,352,520);content=(472,100,744,532)
    for e in s.elements:
        if e.kind!='text':continue
        e.line_height=profile.typography.heading_line_height if e.role=='title' or e.weight>=600 else profile.typography.body_line_height
        if e.role=='title':
            size=profile.typography.title*profile.scale*variant
            if family in ('cover','closing','hero-statement'):size*=1.25
            e.font_size=max(32,min(72,round(size)));box(e,title);e.text_align=spec.alignment
        elif e.role in ('footer','eyebrow'):
            if e.role=='footer':box(e,(content[0]+content[2]-64 if family=='full-bleed-right' else 1152,668,64,24))
            else:box(e,(title[0],24,title[2],24))
        else:e.font_size=max(22,min(40,round((profile.typography.body+(3 if e.weight>=600 else 0))*profile.scale*density)))
    # Background panels intentionally contain content; unknown decorations are retained.
    for e in s.elements:
        if e.kind=='shape' and not e.group_id:
            if e.shape_purpose=='background_panel':box(e,(content[0]-12,content[1]-12,content[2]+24,content[3]+24))
            elif e.width<=100 and e.height<=8:box(e,(title[0],min(650,title[1]+title[3]+18),min(80,title[2]),4))
    grouped={}
    for e in s.elements:
        if e.group_id:grouped.setdefault(e.group_id,[]).append(e)
    loose=[e for e in s.elements if e.kind=='text' and e.role=='body' and not e.group_id]
    x,y,w,h=content
    if s.semantic_kind=='process' and grouped:
        # Connections get a full-width band above explanation/media for lateral photos.
        band=(64,212,1152,116)
        if family in ('full-bleed-left','full-bleed-right'):band=(x,212,w,116)
        columns=len(grouped);bw=(band[2]-gap*(columns-1))/(columns or 1)
        cells=[(band[0]+i*(bw+gap),band[1],bw,band[3]) for i in range(columns)]
        if images and placement in ('left','right','background') and family not in ('full-bleed-left','full-bleed-right'):
            content=(x,368,w,272);media=(media[0],368,media[2],272)
        elif images and placement=='bottom':content=(x,348,w,94)
        else:content=(x,380,w,260)
        flow(loose,content,12,spec.alignment)
    elif grouped:
        # Reserve a separate area for examples/common explanations; never merge groups.
        loose_h=min(h*.34,max(88,sum(estimate(e,w) for e in loose)+12)) if loose else 0
        gh=h-loose_h-(gap if loose else 0);count=len(grouped)
        cols=2 if count>1 else 1
        if spec.grouping=='rows' or w<620:cols=1
        if family=='comparison' and w>=620:cols=2
        if family=='bento' and count==3 and w>=620:
            cells=[(x,y,w*.52-gap/2,gh),(x+w*.52+gap/2,y,w*.48-gap/2,(gh-gap)/2),(x+w*.52+gap/2,y+(gh+gap)/2,w*.48-gap/2,(gh-gap)/2)]
        else:
            rows=math.ceil(count/cols);cw=(w-gap*(cols-1))/cols;ch=(gh-gap*(rows-1))/rows
            cells=[(x+(i%cols)*(cw+gap),y+(i//cols)*(ch+gap),cw,ch) for i in range(count)]
        flow(loose,(x,y+gh+gap,w,loose_h),12,spec.alignment)
    else:
        cells=[];flow(loose,content,gap,spec.alignment)
    for members,rect in zip(grouped.values(),cells):
        gx,gy,gw,gh=rect;pad=16 if gw<400 or gh<180 else 24
        for e in members:
            if e.kind=='shape':
                if e.shape_purpose in ('semantic_container','diagram_node','background_panel'):box(e,rect)
                else:box(e,(gx,gy,4,gh))
        flow([e for e in members if e.kind=='text'],(gx+pad,gy+pad,gw-2*pad,gh-2*pad),10,spec.alignment)
    if images:image_boxes(images,media,gap,spec.media_aspect_ratio)
    from app.preservation import restore
    return Slide.model_validate(restore(slide,s).model_dump(mode='json'))
