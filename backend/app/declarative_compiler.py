"""Compile declarative plans into bounded editable IR before shared measurement."""
from __future__ import annotations
from dataclasses import dataclass
from uuid import uuid5
from app.canvas import CanvasContext
from app.composition_context import canonical,digest
from app.composition_layouts import box
from app.declarative_contracts import GenerativeLayoutPlan
from app.preservation import restore,violations,raster_violations
from app.schemas import Element,Presentation,Slide

COMPILER_VERSION='visual-component-compiler.v1'


@dataclass(frozen=True)
class CompiledLayout:
    deck:Presentation
    slide:Slide
    original:Slide
    runtime:dict
    report:dict


def frame_rect(node,canvas):
    import math
    x,y,w,h=(0,0,canvas.width,canvas.height) if node.space=='canvas' else canvas.available
    f=node.frame;left=round(x+f.x*w,3);top=round(y+f.y*h,3)
    right=math.floor((x+f.x*w+f.width*w)*1000)/1000;bottom=math.floor((y+f.y*h+f.height*h)*1000)/1000
    return left,top,max(.001,right-left),max(.001,bottom-top)


def canvas_kind(canvas):
    values=[]
    if canvas.physical:values.append('physical')
    else:values.append('presentation')
    values.append('square' if canvas.width==canvas.height else 'portrait' if canvas.portrait else 'landscape')
    return values


def _check_relations(plan,rects):
    for relation in plan.relations:
        if relation.source not in rects or relation.target not in rects:raise ValueError('Spatial relation references an unbound layout node')
        a,b=rects[relation.source],rects[relation.target]
        ok={'left_of':a[0]+a[2]<=b[0]+1,'above':a[1]+a[3]<=b[1]+1,
            'aligned_left':abs(a[0]-b[0])<=1,'aligned_bottom':abs(a[1]+a[3]-b[1]-b[3])<=1,
            'contains':a[0]<=b[0] and a[1]<=b[1] and a[0]+a[2]>=b[0]+b[2] and a[1]+a[3]>=b[1]+b[3]}[relation.kind]
        if not ok:raise ValueError(f'Declarative relation {relation.kind} is not satisfied by authored frames')


def compile_plan(deck,source,plan):
    canvas=CanvasContext.from_presentation(deck)
    if not any(kind in canvas_kind(canvas) for kind in plan.eligible_canvas):raise ValueError('Declarative plan is ineligible for this CanvasContext')
    rects={n.id:frame_rect(n,canvas) for n in plan.nodes};_check_relations(plan,rects)
    nodes={n.id:n for n in plan.nodes};slide=source.model_copy(deep=True);by_id={str(e.id):e for e in slide.elements}
    groups={gid:[e for e in slide.elements if e.group_id==gid] for gid in dict.fromkeys(e.group_id for e in slide.elements if e.group_id)}
    title=[e for e in slide.elements if e.kind=='text' and e.role=='title'];loose=[e for e in slide.elements if e.kind=='text' and e.role not in ('title','footer') and not e.group_id]
    footer=[e for e in slide.elements if e.kind=='text' and e.role=='footer'];images=[e for e in slide.elements if e.kind=='image']
    if len(title)!=1:raise ValueError('Declarative compiler requires exactly one native title')
    assigned={};text_nodes={};runtime_nodes=[];group_plans=[];additions=[]
    def claim(elements,node):
        for e in elements:
            if str(e.id) in assigned:raise ValueError('Native element is bound more than once')
            assigned[str(e.id)]=node.id
            if e.kind=='text':text_nodes[str(e.id)]=node.id
    for node in plan.nodes:
        allowed_treatments={'group':('plain','panel'),'decoration':('surface','accent')}.get(node.binding,('plain',))
        if node.treatment not in allowed_treatments:raise ValueError(f'Treatment {node.treatment} is not implemented for binding {node.binding}')
        if canvas.physical and node.binding in ('title','loose','group','footer') and node.space!='safe':
            raise ValueError('Text and semantic content require physical safe space')
        rect=rects[node.id]
        if node.binding=='title':members=title
        elif node.binding=='loose':members=loose
        elif node.binding=='footer':members=footer
        elif node.binding=='group':
            if node.ref not in groups:raise ValueError('Declarative semantic group does not exist')
            members=groups[node.ref];group_plans.append({'id':node.ref,'width':rect[2],'padding':node.padding,'leading':0,'node':node.id})
        elif node.binding=='image':
            if node.ref and node.ref not in by_id:raise ValueError('Unknown image reference in declarative plan')
            members=[by_id[node.ref]] if node.ref else images
            if len(members)!=1 or members[0].kind!='image':raise ValueError('Image node requires one existing image')
        else:members=[]
        claim(members,node);runtime_nodes.append({'id':node.id,'binding':node.binding,'ref':node.ref,'rect':list(rect),'anchor':node.anchor,
            'flow':node.flow,'padding':node.padding,'gap':node.gap,'layer':node.layer,'treatment':node.treatment,'priority':node.priority})
        if node.binding=='decoration':
            if node.layer!=0:raise ValueError('Native background decorations must use layer 0')
            if node.treatment not in ('surface','accent'):raise ValueError('Decoration needs a native color treatment')
            identity=uuid5(source.id,'declarative/'+plan.id+'/'+node.id)
            if str(identity) in by_id:raise ValueError('Generated native ID collision with source content')
            shape=Element.model_validate(dict(id=identity,kind='shape',role='decoration',shape_purpose='background_panel',container_style='panel',
                x=rect[0],y=rect[1],width=rect[2],height=rect[3],fill=deck.theme.accent if node.treatment=='accent' else deck.theme.surface,
                z_index=node.layer,radius=0),context={'canvas':canvas})
            additions.append(shape);assigned[str(identity)]=node.id
        elif node.binding=='group':
            x,y,w,h=rect;cy=y+node.padding
            for e in members:
                if e.kind=='shape':
                    box(e,rect);e.z_index=0;e.container_style='plain' if node.treatment=='plain' else 'panel'
                elif e.kind=='text':box(e,(x+node.padding,cy,w-2*node.padding,max(1,(h-2*node.padding)/max(1,len([m for m in members if m.kind=='text'])))));cy+=e.height+node.gap;e.z_index=node.layer
                elif e.kind=='icon':box(e,(x+node.padding,y+node.padding,min(40,w/5),min(40,h/5)));e.z_index=node.layer
        elif node.binding in ('title','loose','footer'):
            x,y,w,h=rect;count=max(1,len(members));cy=y
            for e in members:box(e,(x,cy,w,h/count));cy+=h/count;e.z_index=node.layer
        elif node.binding=='image':members[0].z_index=node.layer;box(members[0],rect)
    missing=[str(e.id) for e in slide.elements if e.kind!='connector' and str(e.id) not in assigned]
    if missing:raise ValueError('Declarative plan leaves native elements unbound: '+','.join(missing))
    if len(slide.elements)+len(additions)>30:raise ValueError('Declarative compilation exceeds the native 30-element budget')
    slide.elements.extend(additions)
    for e in slide.elements:
        if e.kind=='connector':e.x=e.y=0;e.width=canvas.width;e.height=canvas.height
    restore(source,slide)
    slide=Slide.model_validate(slide.model_dump(mode='json'),context={'canvas':canvas})
    result_deck=deck.model_copy(deep=True);result_deck.slides[next(i for i,s in enumerate(deck.slides) if s.id==source.id)]=slide
    runtime={'version':COMPILER_VERSION,'plan_id':plan.id,'nodes':runtime_nodes,'text_nodes':text_nodes,'element_nodes':assigned,'groups':group_plans,
        'fixed_group_widths':True,'canvas_identity':canvas.sha256,'canvas_width':canvas.width,'canvas_height':canvas.height}
    report={'version':COMPILER_VERSION,'plan':plan.model_dump(mode='json'),'source_sha256':digest(canonical(source.model_dump(mode='json'))),
        'compiled_sha256':digest(canonical(slide.model_dump(mode='json'))),'original_element_count':len(source.elements),
        'compiled_element_count':len(slide.elements),'added_native_elements':[{'id':str(e.id),'kind':e.kind,'purpose':e.shape_purpose} for e in additions],
        'bindings':assigned,'visual_groups':'validated plan hierarchy flattened to native z/group semantics; original semantic group IDs retained',
        'approved_original_is_traceable':True}
    return CompiledLayout(result_deck,slide,source.model_copy(deep=True),runtime,report)


def binding_violations(original,candidate,image_loader=None):
    errors=[];old={str(e.id):e for e in original.elements};new={str(e.id):e for e in candidate.elements}
    for identity,e in old.items():
        other=new.get(identity)
        if other is None:errors.append('compiled_original_missing:'+identity);continue
        if e.kind=='text' and e.text!=other.text:errors.append('approved_text_changed:'+identity)
        if e.kind=='image' and any(getattr(e,f)!=getattr(other,f) for f in ('asset_id','image_media','object_fit','focal_x','focal_y','effects')):errors.append('media_changed:'+identity)
        if e.group_id!=other.group_id or e.role!=other.role:errors.append('semantic_binding_changed:'+identity)
        if e.kind=='text' and (e.font_asset_id,e.font_family)!=(other.font_asset_id,other.font_family):errors.append('font_changed:'+identity)
        if e.protection!=other.protection:errors.append('protection_changed:'+identity)
    for identity in new.keys()-old.keys():
        e=new[identity]
        if e.kind!='shape' or e.shape_purpose!='background_panel':errors.append('unexpected_compiled_element:'+identity)
    old_edges={(str(e.connector_from),str(e.connector_to)) for e in original.elements if e.kind=='connector'}
    new_edges={(str(e.connector_from),str(e.connector_to)) for e in candidate.elements if e.kind=='connector'}
    if old_edges!=new_edges:errors.append('connector_endpoints_changed')
    return sorted(set(errors))


def accent_text_collisions(deck,slide):
    from app.composition_qa import overlap
    return ['accent_text_overlap:'+str(p.id)+':'+str(t.id) for p in slide.elements
        if p.kind=='shape' and p.shape_purpose=='background_panel' and p.fill==deck.theme.accent
        for t in slide.elements if t.kind=='text' and overlap(p,t)>4]


def connector_text_collisions(slide):
    from app.visual import connector_points
    def intersects(a,b,box):
        x1,y1=a;x2,y2=b;left,top=box.x,box.y;right,bottom=box.x+box.width,box.y+box.height
        dx,dy=x2-x1,y2-y1;t0,t1=0.0,1.0
        for p,q in ((-dx,x1-left),(dx,right-x1),(-dy,y1-top),(dy,bottom-y1)):
            if abs(p)<1e-9:
                if q<0:return False
                continue
            r=q/p
            if p<0:
                if r>t1:return False
                t0=max(t0,r)
            else:
                if r<t0:return False
                t1=min(t1,r)
        return t0<=t1
    errors=[]
    for connector in slide.elements:
        if connector.kind!='connector':continue
        raw=connector_points(connector,slide.elements);points=[tuple(map(float,p.split(','))) for p in raw.split()]
        for a,b in zip(points,points[1:]):
            for text in slide.elements:
                if text.kind=='text' and intersects(a,b,text):errors.append('connector_text_overlap:'+str(connector.id)+':'+str(text.id))
    return sorted(set(errors))
