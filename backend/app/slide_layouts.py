"""Deterministic single-slide media layout. Current text/assets/IDs stay owned by IR."""
from __future__ import annotations
from collections import Counter
from app.schemas import Presentation,Slide


def text_inventory(slide):return Counter(e.text for e in slide.elements if e.kind=='text')


def reflow(deck,slide,layout,profile,font_loader=None):
    if layout not in ('media_right','media_left','media_bottom','text'):raise ValueError('Unknown authored layout')
    result=slide.model_copy(deep=True);media=[e for e in result.elements if e.kind=='image']
    if layout!='text' and not media:raise ValueError('Add an image block before selecting a media layout')
    if len(media)>4:raise ValueError('At most four existing photos can fit this media layout')
    if layout=='text' and media:raise ValueError('Text-only layout cannot hide existing images; choose a media layout')
    x,y,w,h=(64,224,1152,412) if layout=='text' else (64,224,680,412) if layout=='media_right' else (536,224,680,412) if layout=='media_left' else (64,216,1152,246)
    body=[e for e in result.elements if e.kind=='text' and e.role not in ('title','footer','eyebrow')]
    for e in result.elements:
        if e.kind=='text' and e.role=='title':e.x=64;e.y=48;e.width=1152;e.height=144
        if e.kind=='text' and e.role=='eyebrow':e.x=64;e.y=16;e.width=1152;e.height=24
    diagram_media=False
    if any(e.kind=='connector' for e in result.elements):
        connected={key for e in result.elements if e.kind=='connector' for key in (e.connector_from,e.connector_to)}
        nodes=[e for e in result.elements if e.id in connected]
        if nodes and len(media)==1 and layout in ('media_right','media_left'):
            # Keep the process readable across the full width, with explanation
            # and a normally proportioned photograph beneath it. A thin panoramic
            # crop must not be the automatic fallback for a useful photo.
            labels={e.id:next((n.id for n in nodes if n.x<=e.x+e.width/2<=n.x+n.width and n.y<=e.y+e.height/2<=n.y+n.height),None) for e in body}
            left=min(n.x for n in nodes);right=max(n.x+n.width for n in nodes);factor=1152/max(1,right-left)
            for n in nodes:n.x=64+(n.x-left)*factor;n.width*=factor;n.y=224;n.height=112
            lookup={n.id:n for n in nodes};paragraphs=[]
            for e in body:
                if labels[e.id]:
                    n=lookup[labels[e.id]];e.x=n.x+12;e.y=n.y+12;e.width=max(1,n.width-24);e.height=88;e.font_size=min(e.font_size,28)
                else:paragraphs.append(e)
            for i,e in enumerate(paragraphs):
                e.x=64 if layout=='media_right' else 536;e.y=374+i*248/max(1,len(paragraphs));e.width=680;e.height=248/max(1,len(paragraphs))-8
            diagram_media=True
        else:
        # Preserve the attached diagram and all node IDs. Connector routes follow
        # nodes automatically. No model-supplied pixel arithmetic is executed.
            content=[e for e in result.elements if e.kind=='shape' or e in body]
            if content:
                left=min(e.x for e in content);top=min(e.y for e in content);right=max(e.x+e.width for e in content);bottom=max(e.y+e.height for e in content)
                sx,sy=w/max(1,right-left),h/max(1,bottom-top)
                for e in content:e.x=x+(e.x-left)*sx;e.y=y+(e.y-top)*sy;e.width*=sx;e.height*=sy
    else:
        # Layout change replaces decorative panels, never text or photographs.
        result.elements=[e for e in result.elements if e.kind!='shape' or e.protection is not None or e.shape_purpose in ('semantic_container','diagram_node')]
        from app.renderers.engine import rendered_page,render_html
        start=max(16,round(profile.typography.body*profile.scale));minimum=min(start,24)
        for size in range(start,minimum-1,-1):
            for e in body:
                e.x=x;e.y=y;e.width=w;e.height=1
                e.font_size=min(36,size+5) if e.weight>=600 else size
                e.line_height=profile.typography.heading_line_height if e.weight>=600 else profile.typography.body_line_height
            measured=result.model_copy(deep=True)
            for e in measured.elements:
                if e.kind=='image':e.asset_id=None
            measure_deck=deck.model_copy(update={'slides':[measured]})
            with rendered_page(render_html(measure_deck,font_loader=font_loader)) as page:
                heights=page.locator('.element[data-kind="text"]').evaluate_all('es=>Object.fromEntries(es.map(e=>[e.dataset.elementId,e.scrollHeight]))')
            required=[max(1,heights[str(e.id)])+2 for e in body]
            if sum(required)+8*max(0,len(body)-1)<=h:break
        cursor=y;available=h-8*max(0,len(body)-1);factor=min(1,available/max(1,sum(required)))
        for e,height in zip(body,required):e.y=cursor;e.height=max(1,height*factor);cursor+=e.height+8
    if media:
        mx,my,mw,mh=(800,240,416,368) if layout=='media_right' else (64,240,416,368) if layout=='media_left' else (64,488,1152,160)
        if diagram_media:my=374;mh=248
        gap=16;cols=2 if len(media)>1 else 1;rows=(len(media)+cols-1)//cols
        for i,e in enumerate(media):
            e.x=mx+(i%cols)*(mw+gap)/cols;e.y=my+(i//cols)*(mh+gap)/rows
            e.width=(mw-gap*(cols-1))/cols;e.height=(mh-gap*(rows-1))/rows
            if e.effects and e.effects.frame=='circle':
                size=min(e.width,e.height);e.x+=(e.width-size)/2;e.y+=(e.height-size)/2;e.width=e.height=size
    from app.preservation import restore
    result=Slide.model_validate(restore(slide,result).model_dump())
    if text_inventory(result)!=text_inventory(slide):raise ValueError('Layout must preserve current text verbatim')
    return result
