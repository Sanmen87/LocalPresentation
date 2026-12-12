"""Authored research intents, explicitly not represented as local-model output."""
from app.declarative_contracts import GenerativeLayoutPlan,LayoutNode,RelativeFrame,SpatialRelation,VisualGroup


def node(identity,binding,x,y,w,h,**values):return LayoutNode(id=identity,binding=binding,frame=RelativeFrame(x=x,y=y,width=w,height=h),**values)


def plan_for(slide,canvas,position=0,total=1):
    groups=list(dict.fromkeys(e.group_id for e in slide.elements if e.group_id and e.kind in ('text','icon')))
    loose=[e for e in slide.elements if e.kind=='text' and e.role not in ('title','footer') and not e.group_id]
    images=[e for e in slide.elements if e.kind=='image'];dense=sum(len(e.text) for e in loose)>600
    kinds=('physical','portrait') if canvas.physical and canvas.portrait else ('physical','landscape') if canvas.physical else ('presentation','landscape') if not canvas.portrait else ('presentation','portrait')
    nodes=[];relations=[]
    def add(n):nodes.append(n);return n
    if images:
        if len(images)>1:raise ValueError('Authored declarative research plan supports one existing image per page')
        if canvas.portrait:
            add(node('title','title',.02,.07,.9,.22,anchor='center',priority=5));add(node('copy','loose',.04,.32,.56,.2,anchor='center'))
            add(node('media','image',.08,.55,.9,.38,anchor='center',layer=4));add(node('media-field','decoration',.05,.53,.9,.42,treatment='surface',layer=0))
            add(node('accent','decoration',.02,.29,.18,.012,treatment='accent',layer=0))
        else:
            add(node('title','title',0,.08,.43,.24,anchor='center',priority=5));add(node('copy','loose',0,.4,.43,.42,anchor='center'))
            add(node('media','image',.52,.01,.48,.92,anchor='center',layer=4));add(node('media-field','decoration',.49,0,.51,1,treatment='surface',layer=0))
            add(node('accent','decoration',0,.02,.2,.014,treatment='accent',layer=0))
        relations.extend([SpatialRelation(kind='above',source='title',target='copy'),SpatialRelation(kind='left_of',source='copy',target='media')] if not canvas.portrait else [SpatialRelation(kind='above',source='title',target='copy'),SpatialRelation(kind='above',source='copy',target='media')])
    elif not groups:
        if dense:
            add(node('title','title',0,.02,1,.16,anchor='center',priority=4));add(node('copy','loose',0,.22,1,.69,anchor='center',gap=16))
            add(node('accent','decoration',0,.185,.12,.009,treatment='accent',layer=0))
        else:
            add(node('title','title',.06,.14,.84,.2,anchor='center',priority=5));add(node('copy','loose',.4,.4,.56,.4,anchor='center',gap=16))
            add(node('copy-field','decoration',.37,.375,.61,.445,treatment='surface',layer=0));add(node('accent','decoration',0,.095,.012,.23,treatment='accent',layer=0))
            relations.append(SpatialRelation(kind='above',source='title',target='copy'))
    else:
        has_loose=bool(loose);add(node('title','title',0,.015,.78,.14,anchor='center',priority=4))
        if has_loose:add(node('copy','loose',0,.17,1,.2 if canvas.portrait else .24,anchor='center',gap=10))
        start=.42 if has_loose else .2
        if slide.semantic_kind=='process':
            for i,gid in enumerate(groups):
                if canvas.portrait:
                    h=.145 if has_loose else .2;y=start+i*(h+.035);x=(.0,.14,.07,.18)[i%4]
                    add(node('group-'+str(i),'group',x,y,.82,h,ref=gid,anchor='center',treatment='panel',padding=18))
                    if i:relations.append(SpatialRelation(kind='above',source='group-'+str(i-1),target='group-'+str(i)))
                else:
                    y=start+(.07 if i%2 else 0);h=.3 if has_loose else .48
                    add(node('group-'+str(i),'group',i*(1/len(groups)),y,1/len(groups)-.035,h,ref=gid,anchor='center',treatment='panel',padding=18))
                    if i:relations.append(SpatialRelation(kind='left_of',source='group-'+str(i-1),target='group-'+str(i)))
            add(node('process-accent','decoration',0,start-.025,.12,.012,treatment='accent',layer=0))
        elif slide.semantic_kind=='comparison':
            add(node('group-0','group',0,start+.07,.46,.42 if has_loose else .55,ref=groups[0],anchor='center',treatment='panel',padding=20))
            add(node('group-1','group',.54,start,.46,.42 if has_loose else .55,ref=groups[1],anchor='center',treatment='panel',padding=20))
            relations.append(SpatialRelation(kind='left_of',source='group-0',target='group-1'))
            add(node('compare-accent','decoration',.49,start,.018,.46,treatment='accent',layer=0))
        else:
            if len(groups)==2:
                frames=[(0,start+.06,.56,.5),(.6,start,.4,.56)]
            else:
                frames=[(0,start,.57,.27),(.61,start,.39,.43),(.0,start+.31,.57,.3)]
                for i in range(3,len(groups)):frames.append((.61,start+.47,.39,.2))
            for i,(gid,frame) in enumerate(zip(groups,frames)):
                add(node('group-'+str(i),'group',*frame,ref=gid,anchor='center',treatment='panel',padding=20))
            add(node('bento-accent','decoration',.575,start,.014,.43,treatment='accent',layer=0))
        if has_loose:relations.append(SpatialRelation(kind='above',source='copy',target='group-0'))
        relations.append(SpatialRelation(kind='above',source='title',target='group-0'))
    add(node('footer','footer',0,.95,1,.035,anchor='center',priority=1,layer=6))
    root=VisualGroup(id='root',children=tuple(n.id for n in nodes if n.binding!='decoration'),purpose='visual')
    layer=VisualGroup(id='backgrounds',children=tuple(n.id for n in nodes if n.binding=='decoration') or ('footer',),purpose='layer')
    # Empty decorative sets are represented through footer membership to keep the
    # research graph typed without inventing a native decoration.
    groupspec=[root] if not any(n.binding=='decoration' for n in nodes) else [VisualGroup(id='composition',children=('root','backgrounds'),purpose='visual'),root,layer]
    return GenerativeLayoutPlan(id=f'declarative-{slide.semantic_kind or "text"}-{"media" if images else "native"}',
        intent='Authored asymmetric spatial graph with explicit native bindings, visual priority and layered background regions',
        eligible_canvas=kinds,asymmetry=.75 if images or not groups else .6,component_ids=('declarative-native-regions',),nodes=tuple(nodes),
        visual_groups=tuple(groupspec),relations=tuple(relations))
