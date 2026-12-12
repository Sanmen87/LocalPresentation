"""Deterministic native page source from approved text and optional semantic data."""
from uuid import UUID,uuid5
from datetime import datetime,timezone
from app.canvas import CanvasContext
from app.schemas import Presentation,Theme,AITrace,ArtisticCompositionSpec
from app.page_composition import page_policy


def seed(project_id,brief,outline,provider,model,*,theme=None,scenes=None,created_at=None):
    from app.presentation import THEMES
    canvas=CanvasContext.resolve(brief.canvas);namespace=UUID(str(project_id))
    theme=(theme or THEMES.get(brief.style,Theme())).model_copy(deep=True)
    if brief.heading_font:theme.font=brief.heading_font
    policy=page_policy(canvas,brief.typography_profile);x,y,w,h=canvas.available
    stamp=created_at or datetime.now(timezone.utc).isoformat()
    slides=[]
    for i,item in enumerate(outline.slides):
        sid=uuid5(namespace,f'page-{i}');elements=[]
        trace=AITrace(provider=provider,model=model or 'native-page',instruction='Approved native page source',created_at=stamp) if provider in ('mock','lmstudio','ollama') else None
        def add(key,kind,role='body',**values):
            elements.append({'id':str(uuid5(sid,key)),'kind':kind,'role':role,'x':x,'y':y,'width':min(w,600),'height':min(h,100),'color':theme.foreground,'fill':theme.surface,**values})
        scene=scenes[i] if scenes else None
        kind=scene['kind'] if scene else 'text'
        add('title','text','title',text=item.title,font_size=40 if canvas.physical else 44,weight=700,
            text_style={'role':'cover_title' if i==0 and kind=='text' else 'slide_title','dominant':True})
        shared=list(range(len(item.bullets)))
        if scene and scene.get('nodes') and kind in ('cards','comparison','process'):
            # Process indices are citations, not an exhaustive partition. The
            # existing semantic contract permits empty/repeated citations and
            # renders every approved bullet once, separately from node labels.
            shared=list(range(len(item.bullets))) if kind=='process' else list(scene.get('shared_bullet_indices',[]))
            for n,node in enumerate(scene['nodes']):
                gid=f'g{n}'
                add(f'panel-{n}','shape','decoration',group_id=gid,shape_purpose='diagram_node' if kind=='process' else 'semantic_container',container_style='panel',z_index=0,radius=8)
                add(f'label-{n}','text',text=node['label'],group_id=gid,font_size=22,weight=700,color=theme.accent,text_style={'role':'card_title'})
                text='\n'.join(item.bullets[j] for j in node['bullet_indices']) if kind!='process' else ''
                if text:add(f'body-{n}','text',text=text,group_id=gid,font_size=policy.roles['body'].preferred,text_style={'role':'body'})
            if kind=='process':
                for n,edge in enumerate(scene.get('edges',[])):
                    add(f'edge-{n}','connector','decoration',x=0,y=0,width=canvas.width,height=canvas.height,
                        connector_from=str(uuid5(sid,f"panel-{edge['source']}")),connector_to=str(uuid5(sid,f"panel-{edge['target']}")),color=theme.accent)
        for n,index in enumerate(shared):
            add(f'loose-{n}','text',text=item.bullets[index],font_size=policy.roles['body'].preferred,text_style={'role':'body'})
        include=(scene or {}).get('illustration',False) if scenes else brief.include_images
        if include:
            add('image','image','decoration',image_prompt=(scene or {}).get('image_prompt') or item.image_prompt or f'Illustration for {item.title}. No text.',alt=item.title,
                width=min(w,320),height=min(h,240),object_fit='contain')
        add('footer','text','footer',text=f'{i+1:02d}',font_size=13 if canvas.physical else 16,text_style={'role':'footer'},color=theme.accent)
        family='process' if kind=='process' else 'comparison' if kind=='comparison' else 'bento' if kind=='cards' else 'cover' if i==0 else 'closing' if i==len(outline.slides)-1 else 'text-only'
        slides.append({'id':str(sid),'title':item.title,'layout':'custom','semantic_kind':kind,'elements':elements,'notes':item.notes,
            'ai':trace.model_dump(mode='json') if trace else None,'composition':ArtisticCompositionSpec(layout_family=family).model_dump(mode='json')})
    return Presentation.model_validate({'schema_version':'1.19','canvas':brief.canvas.model_dump(mode='json'),
        'project_id':str(project_id),'title':brief.name,'language':brief.language,'theme':theme.model_dump(mode='json'),
        'slides':slides,'generation':{'provider':provider,'model':model or 'native-page','canvas_geometry_version':'canvas-geometry.v1',
            'canvas_composition_policy':'canvas-base.v1'}})
